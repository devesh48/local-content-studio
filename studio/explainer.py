"""Faceless animated explainer rendering."""
import shutil, subprocess, sys, wave
from .util import font, need_ffmpeg, new_job_dir, run, wrap_text, write_post_texts

BG, PANEL, INK, MUTED, ACCENT, ACCENT2 = (13,16,23), (24,29,40), (242,245,250), (160,170,185), (255,176,0), (64,196,255)

def tts_wav(text, out_wav, log=print):
    """Local TTS: Windows SAPI -> espeak(-ng) -> timed silence (captions still carry it)."""
    text = (text or "").strip()
    est = max(2.8, len(text.split()) / 2.3) if text else 2.0  # calm tutorial pace
    txt = out_wav.with_suffix(".txt"); txt.write_text(text, encoding="utf-8")
    if sys.platform.startswith("win") and shutil.which("powershell"):
        script = (
            "Add-Type -AssemblyName System.Speech; "
            "$s = New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.Rate = -1; "  # calm tutorial pace
            
            f"$s.SetOutputToWaveFile('{str(out_wav).replace(chr(39), chr(39)*2)}'); "
            f"$s.Speak((Get-Content -Raw -LiteralPath '{str(txt).replace(chr(39), chr(39)*2)}')); "
            "$s.Dispose()")
        p = subprocess.run(["powershell", "-NoProfile", "-Command", script],
                           capture_output=True, text=True)
        if p.returncode == 0 and out_wav.exists() and out_wav.stat().st_size > 1000:
            return "windows-sapi"
        log(f"SAPI TTS failed ({p.stderr[-300:]}); falling back to silence.")
    for exe in ("espeak-ng", "espeak"):
        if shutil.which(exe):
            p = subprocess.run([exe, "-v", "en", "-s", "148", "-p", "38", "-w", str(out_wav), "-f", str(txt)],
                               capture_output=True, text=True)
            if p.returncode == 0 and out_wav.exists():
                return exe
    sr = 22050
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(b"\x00\x00" * int(sr * est))
    return "silence (no local TTS found — captions only)"

def normalize_wav(src, dst):
    run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-ac", "1", "-ar", "22050",
         "-sample_fmt", "s16", str(dst)])
    with wave.open(str(dst), "rb") as wf:
        return wf.getnframes() / wf.getframerate()

def draw_scene(w, h, title, scene, t, dur, scene_idx, scene_total):
    """One frame. t = seconds into scene. Nodes/arrows appear progressively."""
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (w, h), BG); d = ImageDraw.Draw(img)
    s = (h / 1280.0) if w < h else (h / 720.0)
    # header: series title small, scene heading big, progress dots
    d.text((36*s, 30*s), title.upper()[:60], font=font(True, int(21*s)), fill=ACCENT)
    hf = font(True, int(44*s) if w < h else int(40*s))
    y = 66*s
    for ln in wrap_text(d, scene.get("heading", ""), hf, w - 72*s)[:2]:
        d.text((36*s, y), ln, font=hf, fill=INK); y += 52*s
    for i in range(scene_total):
        cx = w - 40*s - (scene_total - 1 - i) * 26*s
        d.ellipse([cx-7*s, 34*s, cx+7*s, 48*s], fill=ACCENT if i == scene_idx else (70,78,95))
    nodes = [str(n) for n in scene.get("nodes", [])][:6]
    top, bottom = y + 22*s, h - int(195*s)
    if nodes:
        gap = 36*s
        box_h = min(150*s, (bottom - top - gap * (len(nodes) - 1)) / len(nodes))
        if box_h < 46*s:  # many nodes: tighten gaps before shrinking text
            gap = 14*s
            box_h = (bottom - top - gap * (len(nodes) - 1)) / len(nodes)
        box_w = min(w * 0.80, 780*s)
        x0 = (w - box_w) / 2
        total_h = box_h * len(nodes) + gap * (len(nodes) - 1)
        y0 = top + max(0, (bottom - top - total_h) / 2)
        nf = font(True, max(15, int(min(27*s, box_h * 0.36))))
        for i, node in enumerate(nodes):
            appear = 0.25 + i * (max(dur - 0.8, 0.6) * 0.68 / max(len(nodes), 1))
            a = min(1.0, max(0.0, (t - appear) / 0.35))
            if a <= 0:
                continue
            by = y0 + i * (box_h + gap) + (1 - a) * 16*s
            col = tuple(int(PANEL[c] + (ACCENT if i == len(nodes)-1 else ACCENT2)[c] * 0.0) for c in range(3))
            border = ACCENT if i == len(nodes) - 1 else ACCENT2
            fade = lambda c: tuple(int(BG[j] + (c[j] - BG[j]) * a) for j in range(3))
            d.rounded_rectangle([x0, by, x0 + box_w, by + box_h], radius=18*s,
                                fill=fade(PANEL), outline=fade(border), width=max(2, int(3*s)))
            # step number chip
            d.ellipse([x0+16*s, by+box_h/2-19*s, x0+54*s, by+box_h/2+19*s], fill=fade(border))
            num = str(i + 1); nfont = font(True, int(24*s))
            d.text((x0+35*s - d.textlength(num, font=nfont)/2, by+box_h/2-15*s), num,
                   font=nfont, fill=(10,12,18))
            lines = wrap_text(d, node, nf, box_w - 100*s)[:2]
            ty = by + box_h/2 - len(lines) * 17*s
            for ln in lines:
                d.text((x0 + 72*s, ty), ln, font=nf, fill=fade(INK)); ty += 34*s
            if i < len(nodes) - 1:  # arrow to next, grows in
                nxt = 0.25 + (i + 1) * (max(dur - 0.8, 0.6) * 0.68 / max(len(nodes), 1))
                aa = min(1.0, max(0.0, (t - (appear + nxt) / 2) / 0.3))
                if aa > 0:
                    ax, ay1, ay2 = w/2, by + box_h + 4*s, by + box_h + gap - 4*s
                    ay = ay1 + (ay2 - ay1) * aa
                    d.line([ax, ay1, ax, ay], fill=ACCENT, width=max(2, int(4*s)))
                    d.polygon([(ax-9*s, ay-12*s), (ax+9*s, ay-12*s), (ax, ay)], fill=ACCENT)
    # captions: narration revealed word-by-word, bottom pill
    narration = scene.get("narration", "")
    if narration:
        words = narration.split()
        shown = max(1, int(len(words) * min(1.0, t / max(dur - 0.4, 0.5))))
        cf = font(False, int(28*s))
        lines = wrap_text(d, " ".join(words[:shown]), cf, w - 110*s)[-3:]
        pill_h = len(lines) * 38*s + 30*s
        d.rounded_rectangle([30*s, h - pill_h - 34*s, w - 30*s, h - 34*s],
                            radius=20*s, fill=(5,7,11))
        ty = h - pill_h - 19*s
        for ln in lines:
            d.text(((w - d.textlength(ln, font=cf)) / 2, ty), ln, font=cf, fill=(255,255,255)); ty += 38*s
    return img

def render_explainer(spec, quality="720", log=print):
    need_ffmpeg()
    title = spec.get("title", "Explainer")
    scenes = spec.get("scenes") or []
    if not scenes:
        raise RuntimeError("Explainer needs at least one scene.")
    job = new_job_dir(title)
    work = job / "_work"; work.mkdir()
    # narration per scene -> one combined wav + scene durations
    durations, engines = [], []
    combined = job / "narration.wav"
    with wave.open(str(combined), "wb") as out:
        out.setnchannels(1); out.setsampwidth(2); out.setframerate(22050)
        for i, scene in enumerate(scenes):
            raw, norm = work / f"s{i}.wav", work / f"s{i}n.wav"
            engines.append(tts_wav(scene.get("narration", ""), raw, log))
            dur = normalize_wav(raw, norm) + 0.5
            durations.append(dur)
            with wave.open(str(norm), "rb") as wf:
                out.writeframes(wf.readframes(wf.getnframes()))
            out.writeframes(b"\x00\x00" * int(22050 * 0.5))
    log(f"TTS engine: {engines[0]}; total {sum(durations):.1f}s across {len(scenes)} scenes")
    dims = {"720": ((1280, 720), (720, 1280)), "1080": ((1920, 1080), (1080, 1920))}[quality]
    fps = 24
    for label, (w, h) in zip(("16x9", "9x16"), dims):
        out = job / f"explainer-{label}.mp4"
        proc = subprocess.Popen(
            ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
             "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-i", str(combined),
             "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-shortest", str(out)],
            stdin=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            for idx, scene in enumerate(scenes):
                for f in range(int(durations[idx] * fps)):
                    frame = draw_scene(w, h, title, scene, f / fps, durations[idx], idx, len(scenes))
                    proc.stdin.write(frame.tobytes())
            proc.stdin.close()
        except BrokenPipeError:
            pass
        err = proc.stderr.read().decode(errors="replace")
        if proc.wait() != 0:
            raise RuntimeError(f"ffmpeg render failed: {err[-1500:]}")
        log(f"Rendered {out.name}")
    # thumbnail = first scene fully revealed (16:9)
    draw_scene(1280, 720, title, scenes[0], durations[0], durations[0], 0, len(scenes)) \
        .save(job / "thumbnail.jpg", quality=90)
    script = "\n\n".join(f"[{i+1}] {s.get('heading','')}\n{s.get('narration','')}"
                          for i, s in enumerate(scenes))
    (job / "script.txt").write_text(f"{title}\n\n{script}\n", encoding="utf-8")
    write_post_texts(job, title, spec.get("comment", "Full breakdown in the video."),
                     spec.get("credit", ""), spec.get("hashtags", ""), kind="explainer")
    shutil.rmtree(work, ignore_errors=True)
    log(f"Done: {job}")
    return job


SAMPLE = {
    "title": "How to Build a PC",
    "comment": "Building your first PC? Start here. Budget first, parts second, screwdriver last.",
    "hashtags": "pcbuild gamingpc techtok",
    "voice_style": "calm tutorial",
    "scenes": [
        {"heading": "Step 1: Budget and use case first",
         "narration": "First decide your budget and main use: gaming, work, or both. This decides every part you buy.",
         "nodes": ["Set total budget", "Gaming, work, or both?", "Monitor resolution + refresh rate", "Spend most on the GPU for gaming"]},
        {"heading": "Step 2: The parts you need",
         "narration": "A PC needs nine parts. The CPU is the brain, the GPU draws the games, and RAM is short-term memory.",
         "nodes": ["CPU (brain) + cooler", "Motherboard (connects everything)", "RAM (short-term memory)", "GPU (graphics card)", "SSD (storage)", "PSU, case, fans"]},
        {"heading": "Step 3: Check compatibility",
         "narration": "Before buying, check four things match, or parts physically will not fit or work together.",
         "nodes": ["CPU socket = motherboard socket", "RAM generation: DDR4 or DDR5", "PSU wattage covers CPU + GPU", "GPU length fits inside case", "Cooler height fits case width"]},
        {"heading": "Step 4: Assembly order",
         "narration": "Build outside the case first. CPU, cooler, RAM and SSD go on the motherboard, then everything goes in.",
         "nodes": ["CPU + cooler on motherboard", "RAM in slots 2 and 4", "M.2 SSD under its heatsink", "Motherboard into case", "PSU in, cables routed", "GPU into top PCIe slot"]},
        {"heading": "Step 5: Airflow direction",
         "narration": "Fans have a direction. Cool air in at the front and bottom, hot air out the back and top.",
         "nodes": ["Front fans: intake (air in)", "Bottom fans: intake", "Rear fan: exhaust (air out)", "Top fans: exhaust"]},
        {"heading": "Step 6: First boot checklist",
         "narration": "First boot: plug the display into the GPU, not the motherboard. Then enable XMP and install drivers.",
         "nodes": ["Display cable into GPU", "Enable XMP / EXPO in BIOS", "Install Windows + GPU drivers", "Check CPU and GPU temps"]},
    ],
}
