"""Audio-spike (loud moment) detection."""
import array, math, subprocess
from .util import need_ffmpeg

def audio_spikes(path, top_n=10, window_s=0.5):
    """RMS loudness per window from decoded PCM; returns loudest moments."""
    need_ffmpeg()
    sr = 16000
    proc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", str(path), "-vn", "-ac", "1",
         "-ar", str(sr), "-f", "s16le", "-"],
        stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    per = int(sr * window_s)
    levels = []
    try:
        while True:
            raw = proc.stdout.read(per * 2)
            if not raw:
                break
            samples = array.array("h"); samples.frombytes(raw[: len(raw) // 2 * 2])
            if samples:
                rms = math.sqrt(sum(s * s for s in samples) / len(samples)) / 32768.0
                levels.append(rms)
    finally:
        proc.stdout.close(); proc.wait(timeout=30)
    if not levels:
        return []
    mean = sum(levels) / len(levels)
    sd = math.sqrt(sum((x - mean) ** 2 for x in levels) / len(levels)) or 1e-9
    order = sorted(range(len(levels)), key=lambda i: levels[i], reverse=True)
    picked = []
    for i in order:
        t = i * window_s
        if levels[i] < mean + 0.8 * sd:
            break
        if any(abs(t - p["time"]) < 10 for p in picked):
            continue
        picked.append({"time": round(t, 1), "level_db": round(20 * math.log10(levels[i] + 1e-9), 1),
                       "suggested_start": round(max(0, t - 20), 1),
                       "suggested_end": round(t + 10, 1)})
        if len(picked) >= top_n:
            break
    return sorted(picked, key=lambda p: p["time"])
