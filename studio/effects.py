"""Manual editing effects (v0.3): validated options -> FFmpeg filter chains.

All effects optional; defaults = no change. Text overlay is rendered with
Pillow to a transparent PNG (avoids drawtext font/escaping issues on Windows).
"""
from pathlib import Path
from .util import font, need_ffmpeg, new_job_dir, parse_time, probe, run, wrap_text

DEFAULTS = {
    "speed": 1.0, "volume": 100, "mute": False,
    "audio_fade_in": 0.0, "audio_fade_out": 0.0, "normalize": False,
    "video_fade_in": 0.0, "video_fade_out": 0.0,
    "brightness": 0, "contrast": 100, "saturation": 100,
    "text": "", "text_position": "bottom", "text_size": "M",
    "fill": "blur", "zoom": 100,
    "flip": False, "rotate90": False, "reverse": False,
    "minterpolate": False,
    "captions": "", "captions_srt": "",
    "punch_zoom": 1.0, "punch_start": 0.0, "punch_duration": 2.0,
}

def _clamp(v, lo, hi, default):
    try:
        return max(lo, min(hi, float(v)))
    except (TypeError, ValueError):
        return default

def normalize_effects(raw):
    e = dict(DEFAULTS)
    if isinstance(raw, dict):
        e.update({k: v for k, v in raw.items() if k in DEFAULTS})
    e["speed"] = _clamp(e["speed"], 0.25, 2.0, 1.0)
    e["volume"] = _clamp(e["volume"], 0, 200, 100)
    for k in ("audio_fade_in", "audio_fade_out", "video_fade_in", "video_fade_out"):
        e[k] = _clamp(e[k], 0, 10, 0.0)
    e["brightness"] = _clamp(e["brightness"], -50, 50, 0)
    e["contrast"] = _clamp(e["contrast"], 50, 150, 100)
    e["saturation"] = _clamp(e["saturation"], 0, 200, 100)
    e["zoom"] = _clamp(e["zoom"], 100, 200, 100)
    for k in ("mute", "normalize", "flip", "rotate90", "reverse", "minterpolate"):
        e[k] = bool(e[k])
    e["text"] = str(e["text"] or "")[:200]
    if e["text_position"] not in ("top", "center", "bottom"):
        e["text_position"] = "bottom"
    if e["text_size"] not in ("S", "M", "L"):
        e["text_size"] = "M"
    if e["fill"] not in ("blur", "crop"):
        e["fill"] = "blur"
    e["captions"] = str(e["captions"] or "")[:8000]
    e["captions_srt"] = str(e["captions_srt"] or "")[:60000]
    e["punch_zoom"] = _clamp(e["punch_zoom"], 1.0, 2.0, 1.0)
    e["punch_start"] = _clamp(e["punch_start"], 0, 3600, 0.0)
    e["punch_duration"] = _clamp(e["punch_duration"], 0.2, 60, 2.0)
    return e

def _cap_time(v):
    v = v.strip().replace(",", ".")
    parts = v.split(":")
    try:
        return sum(float(x) * 60 ** (len(parts) - 1 - i)
                   for i, x in enumerate(parts))
    except ValueError:
        return None

def parse_captions(e):
    """Manual lines 'start-end text' (sec or mm:ss, relative to clip start)
    plus optional uploaded .srt content. Returns [(start, end, text)]."""
    out = []
    for line in (e.get("captions") or "").splitlines():
        line = line.strip()
        if not line or "-" not in line:
            continue
        span, _, text = line.partition(" ")
        a, _, b = span.partition("-")
        s, en = _cap_time(a), _cap_time(b)
        if s is not None and en is not None and en > s and text.strip():
            out.append((s, en, text.strip()[:160]))
    srt = e.get("captions_srt") or ""
    for block in srt.replace("\r\n", "\n").split("\n\n"):
        lines = [l.strip() for l in block.splitlines() if l.strip()]
        for i, l in enumerate(lines):
            if "-->" in l and i + 1 < len(lines):
                a, _, b = l.partition("-->")
                s, en = _cap_time(a), _cap_time(b.split()[0] if b.split() else "")
                text = " ".join(lines[i + 1:])
                # SRT times are absolute in source; caller offsets by clip start
                if s is not None and en is not None and en > s:
                    out.append((s, en, text[:160], "srt"))
                break
    return out[:60]

def punch_filter(w, h, e):
    """Zoom punch-in via zoompan: smooth 0.3s ramp in/out around the window.
    Times are output-time seconds (after speed)."""
    z, s, d = e["punch_zoom"], e["punch_start"], e["punch_duration"]
    if z <= 1.01:
        return None
    expr = (f"1+{z - 1:.3f}*clip(min((time-{s:.2f})/0.3,"
            f"({s + d:.2f}-time)/0.3),0,1)")
    return f"zoompan=z='{expr}':d=1:s={w}x{h}:fps=30"

def out_duration(start, end, e):
    return max(0.1, (end - start) / e["speed"])

def video_pre_filters(e, dur):
    """Filters applied to source video before format scaling."""
    f = []
    if e["reverse"]:
        f.append("reverse")
    if e["rotate90"]:
        f.append("transpose=1")
    if e["flip"]:
        f.append("hflip")
    if e["minterpolate"] and e["speed"] < 1.0:
        f.append("minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1")
    if e["speed"] != 1.0:
        f.append(f"setpts=PTS/{e['speed']}")
    if e["brightness"] or e["contrast"] != 100 or e["saturation"] != 100:
        f.append(f"eq=brightness={e['brightness']/100:.2f}"
                  f":contrast={e['contrast']/100:.2f}"
                  f":saturation={e['saturation']/100:.2f}")
    if e["video_fade_in"] > 0:
        f.append(f"fade=t=in:st=0:d={e['video_fade_in']}")
    if e["video_fade_out"] > 0:
        st = max(0.0, dur - e["video_fade_out"])
        f.append(f"fade=t=out:st={st:.2f}:d={e['video_fade_out']}")
    return f

def audio_filters(e, dur):
    f = []
    if e["reverse"]:
        f.append("areverse")
    if e["speed"] != 1.0:
        s = e["speed"]
        while s < 0.5:  # atempo floor is 0.5; chain for 0.25x slow-motion
            f.append("atempo=0.5"); s *= 2
        f.append(f"atempo={s}")
    if e["mute"]:
        f.append("volume=0")
    elif e["volume"] != 100:
        f.append(f"volume={e['volume']/100:.2f}")
    if e["normalize"] and not e["mute"]:
        f.append("loudnorm=I=-16:TP=-1.5:LRA=11")
    if e["audio_fade_in"] > 0:
        f.append(f"afade=t=in:st=0:d={e['audio_fade_in']}")
    if e["audio_fade_out"] > 0:
        st = max(0.0, dur - e["audio_fade_out"])
        f.append(f"afade=t=out:st={st:.2f}:d={e['audio_fade_out']}")
    return f

def format_filter(label, w, h, e, pre):
    """Filter graph: [0:v] -> [v]. pre = video_pre_filters list."""
    pre_s = (",".join(pre) + ",") if pre else ""
    zoom = e["zoom"] / 100.0
    if label == "16x9":
        return (f"[0:v]{pre_s}scale={int(w*zoom)}:{int(h*zoom)}"
                f":force_original_aspect_ratio=decrease,"
                f"crop='min(iw\\,{w})':'min(ih\\,{h})',"
                f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black,"
                f"setsar=1,fps=30,format=yuv420p[v]")
    if e["fill"] == "crop":
        return (f"[0:v]{pre_s}scale={int(w*zoom)}:{int(h*zoom)}"
                f":force_original_aspect_ratio=increase,crop={w}:{h},"
                f"setsar=1,fps=30,format=yuv420p[v]")
    # blurred background fill (default); zoom enlarges foreground
    return (f"[0:v]{pre_s}split[a][b];"
            f"[a]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},"
            f"gblur=sigma=36,eq=brightness=-0.18[bg];"
            f"[b]scale={int(w*zoom)}:{int(h*zoom)}"
            f":force_original_aspect_ratio=decrease,crop='min(iw\\,{w})':'min(ih\\,{h})'[fg];"
            f"[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1,fps=30,format=yuv420p[v]")

def text_overlay_png(job, w, h, e):
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    size = {"S": 0.035, "M": 0.05, "L": 0.07}[e["text_size"]]
    fnt = font(True, max(20, int(w * size)))
    lines = wrap_text(d, e["text"], fnt, w - 64)[:4]
    lh = int(w * size * 1.25)
    block = lh * len(lines)
    y = {"top": 40, "center": (h - block) // 2,
         "bottom": h - block - 60}[e["text_position"]]
    pad = 18
    d.rounded_rectangle([24, y - pad, w - 24, y + block + pad], radius=18,
                        fill=(10, 12, 18, 190))
    for ln in lines:
        d.text(((w - d.textlength(ln, font=fnt)) / 2, y), ln,
               font=fnt, fill=(255, 255, 255, 255))
        y += lh
    p = Path(job) / f"_overlay-text-{w}x{h}.png"
    img.save(p)
    return p

def _trim(src, start, end):
    info = probe(src)
    end = min(parse_time(end), info["duration"]) if info["duration"] else parse_time(end)
    start = max(0.0, parse_time(start))
    if end - start < 0.5:
        raise RuntimeError("Selection must be at least 0.5 seconds.")
    return info, start, end

def extract_audio(src, start, end, effects=None, log=print):
    """MP3 of the selected range with speed/volume/fade/normalize applied."""
    need_ffmpeg()
    src = Path(src)
    if not src.exists():
        raise RuntimeError(f"Input video not found: {src}")
    info, start, end = _trim(src, start, end)
    if not info["has_audio"]:
        raise RuntimeError("This video has no audio track to extract.")
    e = normalize_effects(effects)
    dur = out_duration(start, end, e)
    job = new_job_dir(src.stem + "-audio")
    out = job / "audio.mp3"
    af = audio_filters(e, dur)
    cmd = ["ffmpeg", "-y", "-v", "error", "-ss", str(start), "-to", str(end),
           "-i", str(src), "-vn"]
    if af:
        cmd += ["-af", ",".join(af)]
    cmd += ["-c:a", "libmp3lame", "-b:a", "192k", str(out)]
    log("Extracting audio.mp3...")
    run(cmd)
    log(f"Done: {job}")
    return job

def export_gif(src, start, end, effects=None, log=print):
    """Animated GIF (480px wide, 12fps, palette-optimized) of the selection."""
    need_ffmpeg()
    src = Path(src)
    if not src.exists():
        raise RuntimeError(f"Input video not found: {src}")
    info, start, end = _trim(src, start, end)
    if end - start > 30:
        raise RuntimeError("GIF export is capped at 30 seconds — trim a shorter range.")
    e = normalize_effects(effects)
    dur = out_duration(start, end, e)
    job = new_job_dir(src.stem + "-gif")
    out = job / "clip.gif"
    pre = video_pre_filters(e, dur)
    chain = ",".join(pre + ["fps=12", "scale=480:-1:flags=lanczos"])
    vf = f"{chain},split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse"
    log("Exporting clip.gif...")
    run(["ffmpeg", "-y", "-v", "error", "-ss", str(start), "-to", str(end),
         "-i", str(src), "-vf", vf, "-loop", "0", str(out)])
    log(f"Done: {job}")
    return job


def caption_png(job, w, h, text, idx):
    from PIL import Image, ImageDraw
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    fnt = font(True, max(20, int(w * 0.042)))
    lines = wrap_text(d, text, fnt, w - 96)[:3]
    lh = int(w * 0.042 * 1.3)
    block = lh * len(lines)
    y = h - block - int(h * 0.09)
    d.rounded_rectangle([32, y - 14, w - 32, y + block + 14], radius=14,
                        fill=(0, 0, 0, 185))
    for ln in lines:
        d.text(((w - d.textlength(ln, font=fnt)) / 2, y), ln,
               font=fnt, fill=(255, 255, 255, 255))
        y += lh
    p = Path(job) / f"_overlay-cap{idx}-{w}x{h}.png"
    img.save(p)
    return p
