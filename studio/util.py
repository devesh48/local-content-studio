"""Shared paths and helpers. BASE is the local-content-studio folder."""
import json, os, re, shutil, subprocess, time
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
INPUT_DIR = BASE / "input"
OUTPUT_DIR = BASE / "output"
HOST, PORT = "127.0.0.1", 8765          # loopback only — do not change to 0.0.0.0
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".webm", ".m4v"}
MAX_UPLOAD = 4 * 1024**3
CONFIG_PATH = BASE / "config.json"  # local only, gitignored, may hold local-server key

# ---------------------------------------------------------------- utilities
def slugify(s, fallback="job"):
    s = re.sub(r"[^a-zA-Z0-9]+", "-", (s or "").strip().lower()).strip("-")
    return (s[:48] or fallback)

def new_job_dir(name):
    d = OUTPUT_DIR / f"{slugify(name)}-{time.strftime('%Y%m%d-%H%M%S')}"
    d.mkdir(parents=True, exist_ok=True)
    return d

def run(cmd, **kw):
    p = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if p.returncode != 0:
        raise RuntimeError(f"Command failed: {' '.join(map(str, cmd[:6]))}...\n{p.stderr[-2000:]}")
    return p

def need_ffmpeg():
    for exe in ("ffmpeg", "ffprobe"):
        if not shutil.which(exe):
            raise RuntimeError(f"{exe} not found on PATH. Install ffmpeg first (see README).")

def probe(path):
    out = run(["ffprobe", "-v", "error", "-show_entries",
               "format=duration,size:stream=codec_type,width,height,"
               "avg_frame_rate,r_frame_rate",
               "-of", "json", str(path)]).stdout
    data = json.loads(out)
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), {})
    fps = None
    for key in ("avg_frame_rate", "r_frame_rate"):
        raw = str(video.get(key) or "")
        if "/" in raw:
            num, _, den = raw.partition("/")
            try:
                if float(den):
                    fps = round(float(num) / float(den), 2)
                    break
            except ValueError:
                pass
    fmt = data.get("format", {})
    size = fmt.get("size")
    if not size:
        try:
            size = Path(path).stat().st_size
        except OSError:
            size = 0
    return {
        "duration": float(fmt.get("duration", 0) or 0),
        "has_audio": any(s.get("codec_type") == "audio" for s in streams),
        "width": video.get("width"),
        "height": video.get("height"),
        "fps": fps,
        "size": int(size or 0),
    }

def font(bold, size):
    from PIL import ImageFont
    candidates = (
        [r"C:\Windows\Fonts\segoeuib.ttf", r"C:\Windows\Fonts\arialbd.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"] if bold else
        [r"C:\Windows\Fonts\segoeui.ttf", r"C:\Windows\Fonts\arial.ttf",
         "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"])
    for c in candidates:
        if os.path.exists(c):
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()

def wrap_text(draw, text, fnt, max_w):
    words, lines, cur = (text or "").split(), [], ""
    for w in words:
        trial = f"{cur} {w}".strip()
        if draw.textlength(trial, font=fnt) <= max_w or not cur:
            cur = trial
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines

def write_post_texts(job, headline, comment, credit, hashtags, kind="clip"):
    tags = " ".join(t if t.startswith("#") else f"#{t}" for t in (hashtags or "").replace(",", " ").split())
    credit_line = f"\nCredit: {credit}" if credit else ""
    sections = [
        ("X / TWITTER", f"{headline}\n\n{comment}{credit_line}\n\n{tags}"),
        ("YOUTUBE SHORTS", f"TITLE: {headline}\n\n{comment}{credit_line}\n\n{tags} #Shorts"),
        ("INSTAGRAM REELS", f"{headline}\n\n{comment}{credit_line}\n\n.\n.\n.\n{tags} #reels"),
    ]
    (job / "posts.txt").write_text(
        "\n\n".join(f"===== {name} =====\n{body.strip()}" for name, body in sections) + "\n",
        encoding="utf-8")

def parse_time(value):
    """Accept seconds (90), mm:ss (1:30), or hh:mm:ss (1:02:03.5)."""
    if isinstance(value, (int, float)):
        return float(value)
    parts = str(value).strip().split(":")
    if not 1 <= len(parts) <= 3 or any(p == "" for p in parts):
        raise RuntimeError(f"Time must be seconds, mm:ss, or hh:mm:ss — got {value!r}")
    try:
        nums = [float(p) for p in parts]
    except ValueError:
        raise RuntimeError(f"Time must be seconds, mm:ss, or hh:mm:ss — got {value!r}")
    if any(n < 0 for n in nums) or any(n >= 60 for n in nums[1:]):
        raise RuntimeError(f"Minutes/seconds part must be under 60 — got {value!r}")
    total = 0.0
    for n in nums:
        total = total * 60 + n
    return total
