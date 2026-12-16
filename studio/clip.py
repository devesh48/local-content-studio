"""Clip package rendering (single + batch), CLI preview, thumbnail filmstrip."""
import hashlib, json, re
from pathlib import Path
from .effects import (audio_filters, caption_png, format_filter,
                      normalize_effects, out_duration, parse_captions,
                      punch_filter, text_overlay_png, video_pre_filters)
from .util import (INPUT_DIR, need_ffmpeg, new_job_dir, parse_time, probe,
                   run, write_post_texts)

DIMS = {"720": {"9x16": (720, 1280), "16x9": (1280, 720)},
        "1080": {"9x16": (1080, 1920), "16x9": (1920, 1080)}}

def clip_title(src, start, end, number=None):
    """Naming without headlines: source filename + clip number + timestamps."""
    def ts(v):
        v = int(round(v)); return f"{v // 60}:{v % 60:02d}"
    base = Path(src).stem
    return f"{base} clip {number} ({ts(start)}-{ts(end)})" if number else \
        f"{base} ({ts(start)}-{ts(end)})"

def grab_thumbnail(src, time_s, out):
    """Save one frame as thumbnail.jpg (1080x1920 vertical crop, no text)."""
    need_ffmpeg()
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    run(["ffmpeg", "-y", "-v", "error", "-ss", str(max(0.0, float(time_s))),
         "-i", str(src), "-frames:v", "1",
         "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920",
         str(out)])
    return out

def filmstrip_frames(src, count=12):
    """Sample `count` small frames across the source for the thumbnail picker.

    Cached under input/.thumbs/<key>/ (key includes size+mtime so a replaced
    file re-samples). Returns [{time, file}] where file is relative to
    input/.thumbs and served loopback-only via /thumbs/<file>.
    """
    need_ffmpeg()
    src = Path(src)
    if not src.exists():
        raise RuntimeError(f"Input video not found: {src}")
    info = probe(src)
    dur = info["duration"]
    if not dur:
        raise RuntimeError("Could not read video duration for thumbnail strip.")
    st = src.stat()
    key = hashlib.sha1(
        f"{src.name}|{st.st_size}|{int(st.st_mtime)}".encode()).hexdigest()[:12]
    cache = INPUT_DIR / ".thumbs" / f"{src.stem}-{key}"
    cache.mkdir(parents=True, exist_ok=True)
    frames = []
    for i in range(count):
        t = dur * (i + 0.5) / count
        name = f"frame-{i:02d}.jpg"
        out = cache / name
        if not out.exists() or out.stat().st_size == 0:
            run(["ffmpeg", "-y", "-v", "error", "-ss", f"{t:.2f}",
                 "-i", str(src), "-frames:v", "1",
                 "-vf", "scale=180:-2", "-q:v", "4", str(out)])
        frames.append({"time": round(t, 2),
                       "file": f"{cache.name}/{name}"})
    return frames

def _validate_formats(formats):
    formats = tuple(dict.fromkeys(formats or ()))
    if not formats or any(f not in ("9x16", "16x9") for f in formats):
        raise RuntimeError("Select at least one format: 9x16 and/or 16x9.")
    return formats

def _build_commands(src_arg, start, end, quality, formats, e, info,
                    job_dir=None, out_prefix="output"):
    """Build the exact ffmpeg command(s) for a manual render.

    Single source of truth: render_clip() executes these; the dashboard's
    FFmpeg CLI panel previews them (preview only, never executed server-side).
    job_dir set  -> real render: overlay PNGs are created there, outputs are
                    job_dir/clip-<fmt>.mp4.
    job_dir None -> preview: paths are studio-relative (input/..., output/...)
                    so the copied command runs from the studio folder; text /
                    caption overlay PNGs are named as the studio generates
                    them during a real render.
    Returns [(label, out_arg, cmd_list), ...].
    """
    dims = DIMS.get(str(quality), DIMS["720"])
    dur = out_duration(start, end, e)
    pre = video_pre_filters(e, dur)
    af = audio_filters(e, dur)
    built = []
    for label in formats:
        w, h = dims[label]
        out_arg = str(Path(job_dir) / f"clip-{label}.mp4") if job_dir \
            else f"{out_prefix}/clip-{label}.mp4"
        vf = format_filter(label, w, h, e, pre)
        cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(start),
               "-to", str(end), "-i", src_arg]
        idx = 1
        if info.get("has_audio", True):
            a_src = "0:a:0"
        else:
            cmd += ["-f", "lavfi", "-t", str(dur),
                    "-i", "anullsrc=r=48000:cl=stereo"]
            a_src = f"{idx}:a"; idx += 1
        pf = punch_filter(w, h, e)
        if pf:
            vf = vf.replace("[v]", "[pre]") + f";[pre]{pf}[v]"
        overlays = []
        if e["text"]:
            ov = text_overlay_png(job_dir, w, h, e) if job_dir else \
                f"{out_prefix}/_overlay-text-{w}x{h}.png"
            overlays.append((str(ov), None))
        for ci, cap in enumerate(parse_captions(e)):
            cs, ce, ctext = cap[0], cap[1], cap[2]
            if len(cap) > 3:  # SRT: absolute source time -> clip-relative
                cs, ce = cs - start, ce - start
            if ce <= 0 or cs >= end - start:
                continue
            cs, ce = max(0.0, cs) / e["speed"], ce / e["speed"]
            ov = caption_png(job_dir, w, h, ctext, ci) if job_dir else \
                f"{out_prefix}/_overlay-cap{ci}-{w}x{h}.png"
            overlays.append((str(ov), (cs, ce)))
        for ov, window in overlays:
            cmd += ["-i", ov]
            en = (f":enable='between(t,{window[0]:.2f},{window[1]:.2f})'"
                  if window else "")
            vf = vf.replace("[v]", "[base]") + \
                f";[base][{idx}:v]overlay=0:0{en}[v]"
            idx += 1
        if af:
            vf += f";[{a_src}]{','.join(af)}[aout]"
            a_map = "[aout]"
        else:
            a_map = a_src
        cmd += ["-filter_complex", vf, "-map", "[v]", "-map", a_map,
                "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                "-c:a", "aac", "-b:a", "160k", "-ar", "48000",
                "-movflags", "+faststart", "-shortest", out_arg]
        built.append((label, out_arg, cmd))
    return built

def preview_commands(src, start, end, quality="720", formats=("9x16",),
                     effects=None):
    """Exact command strings for the CLI panel. Read-only preview.

    `src` may be a real input Path (probed for duration/audio) or None /
    missing (placeholder input/source.mp4, audio assumed present).
    Args with shell-special characters (filter graph ; [ ] etc.) are
    double-quoted so the command pastes cleanly into PowerShell/cmd.
    """
    formats = _validate_formats(formats)
    e = normalize_effects(effects)
    start = max(0.0, parse_time(start))
    end = parse_time(end)
    if src and Path(src).exists():
        info = probe(src)
        if info["duration"]:
            end = min(end, info["duration"])
        src_arg = f"input/{Path(src).name}"
    else:
        info = {"duration": 0, "has_audio": True}
        src_arg = "input/source.mp4"
    if end - start < 0.5:
        raise RuntimeError("Clip length must be at least 0.5 seconds "
                           "(check start/end).")
    built = _build_commands(src_arg, start, end, quality, formats, e, info)
    def quote(a):
        a = str(a)
        if re.fullmatch(r"[A-Za-z0-9_@%+=:,./\\-]+", a):
            return a
        return '"' + a.replace('"', '\\"') + '"'
    return [" ".join(quote(a) for a in cmd) for _, _, cmd in built]

def render_clip(src, start, end, comment="", credit="", hashtags="",
                quality="720", number=None, out_dir=None, thumb_time=None,
                formats=("9x16",), effects=None, log=print):
    # No headline burned in, no thumbnail generated (Lord, 2026-12-15):
    # thumbnails will be made with AI later; gallery uses the video frame.
    need_ffmpeg()
    src = Path(src)
    if not src.exists():
        raise RuntimeError(f"Input video not found: {src}")
    info = probe(src)
    end = min(parse_time(end), info["duration"]) if info["duration"] else parse_time(end)
    start = max(0.0, parse_time(start))
    if end - start < 1:
        raise RuntimeError("Clip length must be at least 1 second (check start/end).")
    # Format optional (Lord, 2026-12-15): 9:16 vertical default (mobile-first
    # for X/Shorts/Reels), 16:9 landscape only if selected. Render selected only.
    formats = _validate_formats(formats)
    job = Path(out_dir) if out_dir else new_job_dir(src.stem)
    job.mkdir(parents=True, exist_ok=True)
    e = normalize_effects(effects)
    for label, out_arg, cmd in _build_commands(
            str(src), start, end, quality, formats, e, info, job_dir=job):
        w, h = DIMS.get(str(quality), DIMS["720"])[label]
        log(f"Rendering {Path(out_arg).name} ({w}x{h})...")
        run(cmd)
    for p in job.glob("_overlay-*.png"):
        p.unlink()
    if thumb_time is not None and str(thumb_time) != "":
        grab_thumbnail(src, parse_time(thumb_time), job / "thumbnail.jpg")
        log(f"Thumbnail frame saved at {thumb_time}s (no text).")
    title = clip_title(src, start, end, number)
    write_post_texts(job, title, comment, credit, hashtags)
    (job / "clip.json").write_text(json.dumps(
        {"title": title, "start": start, "end": end,
         "source": src.name, "effects": e}, indent=2), encoding="utf-8")
    log(f"Done: {job}")
    return job

def render_batch(src, clips, comment="", credit="", hashtags="",
                 quality="720", project_name=None, thumb_time=None,
                 formats=("9x16",), log=print):
    """Render many clips from one source into one project folder.

    clips: [{"start":..., "end":...}, ...]
    Layout: output/<project>-<timestamp>/clip-01/{...}, clip-02/{...},
    plus posts-all.txt (every clip's posts.txt combined) and manifest.json.
    """
    src = Path(src)
    if not clips:
        raise RuntimeError("No clips selected for batch render.")
    if len(clips) > 20:
        raise RuntimeError("Batch is capped at 20 clips at a time.")
    project = new_job_dir(project_name or src.stem)
    manifest = {"source": src.name, "clips": []}
    combined = []
    for i, clip in enumerate(clips, 1):
        title = clip_title(src, parse_time(clip["start"]), parse_time(clip["end"]), i)
        log(f"Clip {i} of {len(clips)}: {title}")
        sub = project / f"clip-{i:02d}"
        in_range = thumb_time is not None and str(thumb_time) != "" and \
            parse_time(clip["start"]) <= parse_time(thumb_time) <= parse_time(clip["end"])
        render_clip(src, clip["start"], clip["end"], comment, credit,
                    hashtags, quality, number=i, out_dir=sub,
                    thumb_time=thumb_time if in_range else None,
                    formats=formats, log=log)
        manifest["clips"].append({"folder": sub.name, "title": title,
                                  "start": clip["start"], "end": clip["end"]})
        combined.append(f"########## CLIP {i}: {title} ##########\n"
                        + (sub / "posts.txt").read_text(encoding="utf-8"))
    (project / "posts-all.txt").write_text("\n".join(combined), encoding="utf-8")
    (project / "manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8")
    log(f"Batch done: {len(clips)} clips in {project}")
    return project
