"""Loopback-only HTTP server: dashboard, APIs, gallery, ZIP download."""
import json, shutil, tempfile, threading, uuid, zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlparse
from .audio import audio_spikes
from .clip import (filmstrip_frames, grab_thumbnail, preview_commands,
                   render_batch, render_clip)
from .clirun import prepare_cli_run, run_cli_plan
from .effects import export_gif, extract_audio
from .dashboard import DASHBOARD
from .explainer import render_explainer
from .llm import llm_plan, llm_test, load_config, save_config
from .util import HOST, INPUT_DIR, MAX_UPLOAD, OUTPUT_DIR, PORT, VIDEO_EXTS, probe

JOBS = {}
def _job_files(job):
    return sorted(str(p.relative_to(job)) for p in job.rglob("*")
                  if p.is_file() and "_work" not in p.parts
                  and not p.name.startswith("_overlay"))
def start_job(fn):
    jid = uuid.uuid4().hex[:10]
    JOBS[jid] = {"status": "running", "log": [], "files": [], "folder": "", "error": ""}
    def work():
        try:
            job = fn(lambda m: JOBS[jid]["log"].append(str(m)))
            JOBS[jid].update(status="done", folder=job.name,
                             files=_job_files(job))
        except Exception as e:  # surface honestly in UI
            upd = {"status": "error", "error": str(e)}
            job_dir = getattr(e, "job_dir", None)  # partial output, if any
            if job_dir is not None and job_dir.is_dir():
                upd.update(folder=job_dir.name, files=_job_files(job_dir))
            JOBS[jid].update(**upd)
    threading.Thread(target=work, daemon=True).start()
    return jid

# ---------------------------------------------------------------- gallery / zip
def _clip_info(folder, project):
    """Describe one clip folder (or a whole single-clip/explainer project)."""
    meta = {}
    for name in ("clip.json",):
        f = folder / name
        if f.exists():
            try: meta = json.loads(f.read_text(encoding="utf-8"))
            except Exception: pass
    files = sorted(str(p.relative_to(project)) for p in folder.iterdir()
                   if p.is_file() and not p.name.startswith("_overlay"))
    sizes = {f: (project / f).stat().st_size for f in files}
    rel = str(folder.relative_to(project))
    return {"folder": rel, "title": meta.get("title") or folder.name,
            "start": meta.get("start"), "end": meta.get("end"),
            "files": files, "sizes": sizes,
            "formats": [f for f in ("9x16", "16x9")
                        if any(f"clip-{f}.mp4" in x or f"explainer-{f}.mp4" in x
                               for x in files)]}

def gallery(limit=30):
    """Recent projects in output/, newest first, with their clips/files."""
    OUTPUT_DIR.mkdir(exist_ok=True)
    projects = sorted((d for d in OUTPUT_DIR.iterdir() if d.is_dir()),
                      key=lambda d: d.stat().st_mtime, reverse=True)[:limit]
    out = []
    for proj in projects:
        subs = sorted(d for d in proj.iterdir()
                      if d.is_dir() and d.name.startswith("clip-"))
        clips = [_clip_info(d, proj) for d in subs] if subs else [_clip_info(proj, proj)]
        if not any(c["files"] for c in clips):
            continue
        out.append({"project": proj.name, "mtime": int(proj.stat().st_mtime),
                    "clips": clips,
                    "project_files": sorted(p.name for p in proj.iterdir() if p.is_file())})
    return {"projects": out}

def safe_project(name):
    """Resolve output/<name> with traversal protection (single component)."""
    if not name or Path(name).name != name or name in (".", ".."):
        raise ValueError("Invalid project name")
    p = (OUTPUT_DIR / name).resolve()
    if OUTPUT_DIR.resolve() not in p.parents or not p.is_dir():
        raise ValueError("Project not found")
    return p

def zip_project(name):
    """Zip a whole project folder to a temp file; returns (path, download_name)."""
    proj = safe_project(name)
    tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".zip",
                                      prefix="lcs-", dir=str(OUTPUT_DIR))
    tmp.close()
    with zipfile.ZipFile(tmp.name, "w", zipfile.ZIP_STORED) as z:
        for f in sorted(proj.rglob("*")):
            if f.is_file() and "_work" not in f.parts \
                    and not f.name.startswith("_overlay"):
                z.write(f, f"{proj.name}/{f.relative_to(proj)}")
    return Path(tmp.name), f"{proj.name}.zip"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def handle_error(self, request, client_address):
        pass  # browser disconnects (seek/close) are normal, not errors
    def send_json(self, obj, code=200):
        body = json.dumps(obj).encode()
        try:
            self.send_response(code); self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            pass
    def read_json(self):
        n = int(self.headers.get("Content-Length", 0))
        if n > 2_000_000: raise ValueError("Request too large")
        return json.loads(self.rfile.read(n) or b"{}")
    def safe_input(self, name):
        p = (INPUT_DIR / Path(name or "").name).resolve()
        if INPUT_DIR.resolve() not in p.parents or p.suffix.lower() not in VIDEO_EXTS:
            raise ValueError("Invalid input filename")
        return p
    def serve_file(self, p, download=False):
        ctype = {"mp4": "video/mp4", "jpg": "image/jpeg", "png": "image/png",
                 "txt": "text/plain; charset=utf-8", "json": "application/json",
                 "wav": "audio/wav", "mp3": "audio/mpeg",
                 "gif": "image/gif"}.get(p.suffix.lstrip(".").lower(),
                                         "application/octet-stream")
        size = p.stat().st_size
        start, end, code = 0, size - 1, 200
        rng = self.headers.get("Range", "")
        if rng.startswith("bytes="):
            try:
                a, _, b = rng[6:].partition("-")
                start = int(a) if a else max(0, size - int(b))
                end = min(size - 1, int(b)) if a and b else size - 1
                code = 206
            except ValueError:
                start, end, code = 0, size - 1, 200
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(end - start + 1))
        if code == 206:
            self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        if download:
            self.send_header("Content-Disposition",
                             f'attachment; filename="{p.name}"')
        self.end_headers()
        try:
            with open(p, "rb") as f:
                f.seek(start); left = end - start + 1
                while left > 0:
                    chunk = f.read(min(1 << 20, left))
                    if not chunk: break
                    self.wfile.write(chunk); left -= len(chunk)
        except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
            pass  # browser closed/seeked mid-stream (WinError 10054/10053)

    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            body = DASHBOARD.encode()
            try:
                self.send_response(200); self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
            except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
                pass
        elif u.path == "/api/llm/config":
            cfg = load_config()
            self.send_json({"endpoint": cfg["endpoint"], "model": cfg["model"],
                            "has_key": bool(cfg.get("api_key"))})
        elif u.path.startswith("/api/job/"):
            job = JOBS.get(u.path.rsplit("/", 1)[-1])
            self.send_json(job or {"error": "unknown job"}, 200 if job else 404)
        elif u.path == "/api/gallery":
            self.send_json(gallery())
        elif u.path.startswith("/api/zip/"):
            try:
                zpath, zname = zip_project(unquote(u.path[len("/api/zip/"):]))
            except ValueError as e:
                return self.send_json({"error": str(e)}, 404)
            try:
                self.send_response(200)
                self.send_header("Content-Type", "application/zip")
                self.send_header("Content-Length", str(zpath.stat().st_size))
                self.send_header("Content-Disposition",
                                 f'attachment; filename="{zname}"')
                self.end_headers()
                try:
                    with open(zpath, "rb") as f:
                        while True:
                            chunk = f.read(1 << 20)
                            if not chunk: break
                            self.wfile.write(chunk)
                except (ConnectionResetError, ConnectionAbortedError, BrokenPipeError):
                    pass
            finally:
                zpath.unlink(missing_ok=True)
        elif u.path.startswith("/input/"):
            try:
                p = self.safe_input(unquote(u.path[len("/input/"):]))
            except ValueError:
                # thumbnails saved next to input are .jpg, not video exts
                name = Path(unquote(u.path[len("/input/"):])).name
                p = (INPUT_DIR / name).resolve()
                if INPUT_DIR.resolve() not in p.parents or p.suffix.lower() not in (".jpg", ".png"):
                    return self.send_json({"error": "not found"}, 404)
            if not p.is_file():
                return self.send_json({"error": "not found"}, 404)
            self.serve_file(p, download="download" in parse_qs(u.query))
        elif u.path.startswith("/thumbs/"):
            # thumbnail filmstrip cache: input/.thumbs/<key>/frame-XX.jpg only
            thumbs_root = (INPUT_DIR / ".thumbs").resolve()
            p = (thumbs_root / unquote(u.path[len("/thumbs/"):])).resolve()
            if thumbs_root not in p.parents or p.suffix.lower() != ".jpg" \
                    or not p.is_file():
                return self.send_json({"error": "not found"}, 404)
            self.serve_file(p)
        elif u.path.startswith("/files/"):
            p = (OUTPUT_DIR / unquote(u.path[len("/files/"):])).resolve()
            if OUTPUT_DIR.resolve() not in p.parents or not p.is_file():
                return self.send_json({"error": "not found"}, 404)
            self.serve_file(p, download="download" in parse_qs(u.query))
        else:
            self.send_json({"error": "not found"}, 404)
    def do_POST(self):
        try:
            u = urlparse(self.path)
            if u.path == "/api/upload":
                name = Path(parse_qs(u.query).get("filename", [""])[0]).name
                if Path(name).suffix.lower() not in VIDEO_EXTS:
                    raise ValueError("Only video files: mp4, mov, mkv, webm, m4v")
                n = int(self.headers.get("Content-Length", 0))
                if n <= 0 or n > MAX_UPLOAD: raise ValueError("File empty or over 4 GB")
                INPUT_DIR.mkdir(exist_ok=True)
                dest, left = INPUT_DIR / name, n
                with open(dest, "wb") as f:
                    while left:
                        chunk = self.rfile.read(min(1 << 20, left))
                        if not chunk: break
                        f.write(chunk); left -= len(chunk)
                return self.send_json({"filename": name, "bytes": dest.stat().st_size})
            data = self.read_json()
            if u.path == "/api/probe":
                src = self.safe_input(data.get("filename"))
                if not src.is_file():
                    raise ValueError("Input file not found in input folder")
                info = probe(src)
                return self.send_json({
                    "filename": src.name, "width": info["width"],
                    "height": info["height"], "duration": info["duration"],
                    "fps": info["fps"], "size": info["size"],
                    "has_audio": info["has_audio"]})
            if u.path == "/api/filmstrip":
                src = self.safe_input(data.get("filename"))
                if not src.is_file():
                    raise ValueError("Input file not found in input folder")
                frames = filmstrip_frames(src)
                for fr in frames:
                    fr["url"] = "/thumbs/" + "/".join(
                        quote(part) for part in fr["file"].split("/"))
                return self.send_json({"frames": frames})
            if u.path == "/api/cli-preview":
                # Read-only preview of the exact render command(s).
                # Nothing here is executed; Lord can copy into his terminal.
                name = (data.get("filename") or "").strip()
                src = None
                if name:
                    try:
                        cand = self.safe_input(name)
                        src = cand if cand.is_file() else None
                    except ValueError:
                        src = None
                cmds = preview_commands(
                    src, data.get("start", 0), data.get("end", 30),
                    quality=data.get("quality", "720"),
                    formats=data.get("formats") or ["9x16"],
                    effects=data.get("effects"))
                return self.send_json({"commands": cmds})
            if u.path == "/api/cli-run":
                # Run Lord's edited preview command(s) against real
                # ffmpeg. prepare_cli_run validates synchronously
                # (400 on any rejection, before a job exists) and
                # creates output/cli-<timestamp>/; execution is a
                # normal job polled via GET /api/job/<id>.
                command = data.get("command")
                if command is None and isinstance(data.get("commands"), list):
                    command = "\n\n".join(str(c) for c in data["commands"])
                plan = prepare_cli_run(command)
                jid = start_job(lambda log: run_cli_plan(plan, log=log))
                return self.send_json({"job": jid,
                                       "folder": plan["folder"].name})
            if u.path == "/api/spikes":
                return self.send_json({"spikes": audio_spikes(self.safe_input(data.get("filename")))})
            if u.path == "/api/clip":
                src = self.safe_input(data.get("filename"))
                jid = start_job(lambda log: render_clip(
                    src, data["start"], data["end"], data.get("comment", ""),
                    data.get("credit", ""), data.get("hashtags", ""),
                    data.get("quality", "720"), thumb_time=data.get("thumb_time"),
                    formats=data.get("formats") or ["9x16"],
                    effects=data.get("effects"), log=log))
                return self.send_json({"job": jid})
            if u.path in ("/api/extract-audio", "/api/gif"):
                src = self.safe_input(data.get("filename"))
                fn = extract_audio if u.path == "/api/extract-audio" else export_gif
                jid = start_job(lambda log: fn(
                    src, data["start"], data["end"],
                    effects=data.get("effects"), log=log))
                return self.send_json({"job": jid})
            if u.path == "/api/batch":
                src = self.safe_input(data.get("filename"))
                clips = data.get("clips") or []
                if not clips or len(clips) > 20:
                    raise ValueError("Select 1 to 20 clips for batch render.")
                jid = start_job(lambda log: render_batch(
                    src, clips, data.get("comment", ""), data.get("credit", ""),
                    data.get("hashtags", ""), data.get("quality", "720"), thumb_time=data.get("thumb_time"),
                    formats=data.get("formats") or ["9x16"], log=log))
                return self.send_json({"job": jid})
            if u.path == "/api/thumbnail":
                when = float(data.get("time", 0))
                if data.get("project"):
                    proj = safe_project(str(data["project"]))
                    clip_name = str(data.get("clip") or ".")
                    if clip_name != "." and Path(clip_name).name != clip_name:
                        raise ValueError("Invalid clip folder")
                    folder = proj if clip_name == "." else (proj / clip_name).resolve()
                    if folder != proj and proj not in folder.parents:
                        raise ValueError("Invalid clip folder")
                    src = next((folder / n for n in
                                ("clip-9x16.mp4", "explainer-9x16.mp4",
                                 "clip-16x9.mp4", "explainer-16x9.mp4")
                                if (folder / n).exists()), None)
                    if not src:  # old projects: any rendered video will do
                        src = next(iter(sorted(folder.glob("*.mp4"))), None)
                    if not src:
                        raise ValueError("No rendered video in that clip folder")
                    out = grab_thumbnail(src, when, folder / "thumbnail.jpg")
                    rel = str(out.relative_to(OUTPUT_DIR))
                    return self.send_json({"file": rel, "time": when})
                src = self.safe_input(data.get("filename"))
                out = grab_thumbnail(src, when,
                                     INPUT_DIR / f"{src.stem}-thumbnail.jpg")
                return self.send_json({"file": out.name, "time": when})
            if u.path == "/api/delete-clip":
                # Delete ONE clip's output folder (or whole single-clip
                # project). Traversal-safe: project via safe_project(),
                # clip must be a single path component inside it.
                proj = safe_project(str(data.get("project") or ""))
                clip_name = str(data.get("clip") or ".")
                if clip_name == ".":
                    shutil.rmtree(proj)
                    return self.send_json({"deleted": proj.name})
                if Path(clip_name).name != clip_name:
                    raise ValueError("Invalid clip folder")
                folder = (proj / clip_name).resolve()
                if proj not in folder.parents or not folder.is_dir():
                    raise ValueError("Clip folder not found")
                shutil.rmtree(folder)
                # last clip gone -> remove the empty project shell too
                if not any(d.is_dir() and d.name.startswith("clip-")
                           for d in proj.iterdir()):
                    shutil.rmtree(proj)
                return self.send_json({"deleted": f"{proj.name}/{clip_name}"})
            if u.path == "/api/llm/config":
                cfg = save_config(data)
                return self.send_json({"endpoint": cfg["endpoint"], "model": cfg["model"],
                                       "has_key": bool(cfg.get("api_key"))})
            if u.path == "/api/llm/test":
                return self.send_json(llm_test())
            if u.path == "/api/llm/plan":
                if not (data.get("topic") or "").strip():
                    raise ValueError("Give a topic first")
                return self.send_json({"spec": llm_plan(data["topic"].strip(),
                                        data.get("audience") or "complete beginners")})
            if u.path == "/api/explainer":
                jid = start_job(lambda log: render_explainer(
                    data["spec"], data.get("quality", "720"), thumb_time=data.get("thumb_time"), log=log))
                return self.send_json({"job": jid})
            self.send_json({"error": "not found"}, 404)
        except Exception as e:
            self.send_json({"error": str(e)}, 400)

def serve():
    INPUT_DIR.mkdir(exist_ok=True); OUTPUT_DIR.mkdir(exist_ok=True)
    print(f"FFmpeg Studio Local: http://{HOST}:{PORT}  (this PC only — Ctrl+C to stop)")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
