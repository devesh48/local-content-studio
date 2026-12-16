# FFmpeg Studio Local v0.5 — built by Devesh

One handy local tool to create social content on your own PC and post it
manually. No accounts, no API keys, no subscriptions, $0.

v0.5 redesign: the UI layout is based on the Gemini-provided
`ffmpeg_studio_pro.tsx` reference design (header, left nav rail, preview
viewport + inspector, clip deck, render queue table, CLI drawer), translated
to plain HTML/CSS/JS and given its own identity — deep charcoal/navy,
electric cyan-to-violet gradient accents, subtle glow on active nav/progress,
terminal-style CLI drawer. All features below run on the same Python
stdlib + Pillow + FFmpeg backend; nothing was converted to React/Node.

The dashboard has a **left navigation rail** with independent sections
(one visible at a time); the sticky status/progress bar (% / elapsed / ETA)
stays under the header in every section.

**Header** — **Upload Source Video** button at the top right; next to it the
active-file pill and info chips show filename, resolution, duration, fps and
file size (ffprobe). **FFmpeg CLI** button opens a terminal drawer: the exact
command your current Manual range/formats/filter settings will render with,
updating live. The command is **editable and copyable**, and **Run in
FFmpeg** executes it against real FFmpeg with safeguards: ffmpeg binary only,
no shell, inputs must be in `input/`, outputs are written to a fresh
`output/cli-<timestamp>/` folder (shown in Render Queue/Gallery), absolute
paths/traversal/shell metachars/protocols are rejected, and the UI asks for
confirmation first. Output log and progress stream in the drawer. Editing the
command pauses live updates (Reset to generated restores them). Note:
text/caption overlay PNGs are generated during a Manual render, so a CLI
command referencing `output/_overlay*.png` only runs if that file exists.

**Source preview & thumbnail picker** — preview player, **Use this frame as
thumbnail**, plus a scrollable **filmstrip** of 12 frames sampled across the
video; click any frame to save it as `thumbnail.jpg` (1080x1920, no text).
Upload once — Manual Clipper, AI Auto Clipper and Filters & Audio share it.

**1. Manual Clipper** — trim (mm:ss), format checkboxes (9:16 default on,
16:9 off), quality, post text, **Render clip**, **Extract audio only (MP3)**,
**Export GIF** (max 30s). Active filter settings are summarized here.

**2. AI Auto Clipper** — **Find loud moments**, preview each suggested
clip, tick the good ones, **Render selected clips (batch)**. Filters stay off
here; formats/quality/comment/hashtags apply. One `posts.txt` per clip plus
`posts-all.txt`.

**3. Filters & Audio** — every look/sound edit in one section. Settings here
apply when you render from Manual Clipper. All optional, defaults change
nothing, **Reset filters** restores defaults:
- Speed 0.25x/0.5x slow-motion, 0.75x–2x, with audio tempo correction;
  optional smooth slow-motion (frame interpolation, slow render)
- Volume slider, mute, audio fade in/out, loudness normalize
- Video fade in/out; brightness/contrast/saturation sliders
- Flip horizontal, rotate 90°, reverse (slow on long clips)
- Vertical fill: blurred background or crop/fill, crop/zoom slider
- Zoom punch-in: factor (1.0–2.0), start time, duration — smooth ease in/out
- Text overlay: text, top/center/bottom, size (off unless you type text)
- Captions burned in: type lines as `start-end text` (seconds or mm:ss,
  relative to clip start) or upload an `.srt` file (source-video times).
  No auto-transcription.

**4. Faceless Explainer** — see below.

**5. Render Queue** — table of clips queued/rendered (#, name, source range,
format, status queued/rendering %/done/error, size when done) with actions:
▶ preview (plays in a modal), ⬇ download the clip, **ZIP** download the whole
project, 🗑 delete that clip's output folder (asks first, cannot be undone).
Manual renders, AI batch selections, MP3/GIF and explainers add rows; on load
the queue is rebuilt from the `output/` folder.

**6. Gallery** — every project in `output/`, newest first, playable previews,
per-file downloads, **Download all (ZIP)** per project.

Batch output layout:

```
output/<source-name>-<timestamp>/
  clip-01/  clip-9x16.mp4  [clip-16x9.mp4 if ticked]  posts.txt  clip.json  [thumbnail.jpg]
  clip-02/  ...
  posts-all.txt    (every clip's posts.txt combined)
  manifest.json
```

Clips are named by source filename + clip number + timestamps, e.g.
`my-stream clip 1 (0:20-0:30)`.

**Faceless animated explainer:** give it a title and scenes
(heading + narration + flowchart nodes). It renders animated diagram scenes
(boxes and arrows appearing step by step), burned-in captions, and narration
using Windows' built-in voice in a **calm tutorial style** (slower pace) — no camera, no recording. Outputs 16:9 and
9:16 MP4s, thumbnail, script, and post text.

**Not yet (phase 2):** live YouTube/Kick watching and auto-detection
during a stream. v0.1 works on local files. That is deliberate: prove the
clip + batch + gallery loop first, then add the live watcher.

**Rights note:** only clip content you recorded or have permission to reuse.
Adding commentary does not by itself make reposting someone else's stream
copyright-safe.

## Security shape (non-negotiable)

- Server binds **127.0.0.1 only** — reachable from this PC, not your LAN,
  not the internet. Do not port-forward it, do not change the bind address.
- No secrets, no logins, nothing leaves the machine.
- Verify while it runs (PowerShell): `netstat -ano | findstr 8765`
  should show `127.0.0.1:8765` and nothing like `0.0.0.0:8765`.

## Setup on Windows (once) — easiest way

Unzip `local-content-studio.zip` (e.g. to `D:\LocalContentStudio`), open the
`local-content-studio` folder, and **double-click `install.bat`**. It checks
for Python 3.12 and FFmpeg (installs them via winget if missing — if it does,
close the window and double-click `install.bat` again so Windows picks up the
new PATH), creates the `ffmpeg_env` environment in the folder, and installs Pillow.
When it says "Install complete", double-click **`start.bat`** and open
**http://127.0.0.1:8765**. That is the whole setup — no terminal needed.

The manual PowerShell equivalent is below, if you prefer it.

Terminal: **Windows PowerShell (normal, not Administrator)** for steps 2–4.
Step 1 may prompt for admin approval — that is winget installing software.

```powershell
# 1) Prerequisites (skip any already installed)
winget install Python.Python.3.12
winget install Gyan.FFmpeg
```

Close and reopen PowerShell, then verify:

```powershell
python --version    # Python 3.12.x
ffmpeg -version     # ffmpeg version 7.x or newer
```

```powershell
# 2) Unzip local-content-studio.zip to D:\LocalContentStudio, then:
cd D:\LocalContentStudio
python -m venv ffmpeg_env
.\ffmpeg_env\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

If PowerShell blocks `Activate.ps1` (execution policy), run once:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate again.

## Run it (every time)

Terminal: **Windows PowerShell (normal)**, working directory
`D:\LocalContentStudio`, venv activated:

```powershell
cd D:\LocalContentStudio
.\ffmpeg_env\Scripts\Activate.ps1
python app.py serve
```

Then open **http://127.0.0.1:8765** in your browser.
Stop it with **Ctrl+C** in that PowerShell window.
(Or double-click `start.bat` after setup — same thing.)

Outputs land in `output\<source-name>-<timestamp>\`. Inputs you upload land
in `input\`. Post manually: copy your section from `posts.txt` (or
`posts-all.txt` for a batch), attach the matching MP4. Or grab everything
with **Download all (ZIP)** in the Gallery.

## Command line (optional, same engine)

Terminal: PowerShell, venv activated, in `D:\LocalContentStudio`:

```powershell
# Explainer from the included sample
python app.py explainer sample-explainer.json

# Clip package from a local file
python app.py clip --input input\my-stream.mp4 --start 120 --end 165 `
  --comment "Watch till the end." --hashtags "gaming clips"

# Loud-moment suggestions for a file
python app.py spikes --input input\my-stream.mp4
```


## Plan explainers with your local model (reusable, no Jarvis needed)

The dashboard can turn a topic into editable scenes using a model running on
your own PC. Loopback endpoints only — the tool rejects cloud URLs by design.
If no model is running, nothing breaks: edit the scene JSON manually or start
from `sample-explainer.json` (the "How to Build a PC" sample).

### Option A — Ollama (simplest)

Terminal: **Windows PowerShell (normal)**:

```powershell
winget install Ollama.Ollama
ollama pull qwen3:8b
ollama serve
```

Leave `ollama serve` running in that window. In the dashboard explainer card:
preset **Ollama**, endpoint `http://127.0.0.1:11434/v1`, model `qwen3:8b`,
click **Save settings**, then **Test connection**. Type a topic, click
**Generate scene plan**, review/edit the scenes that appear, then render.
Any Ollama model works — type its exact name (check with `ollama list`).

### Option B — Your Basalt / llama.cpp server

Start your local server bound to loopback with its OpenAI-compatible API
(e.g. `http://127.0.0.1:8081/v1`), then in the dashboard choose preset
**Basalt / llama.cpp**, set the model name to exactly what your server
reports (e.g. your Qwen3.8-Flash-Next build), Save, Test connection.
If your server requires an API key, paste it in the key field: it is stored
only in `config.json` in this folder on your PC. **Never share config.json.**
No key is needed for Ollama.

### What the planner does

It sends your topic with a built-in prompt template: 5–7 scenes,
definitions-first, calm tutorial narration, 3–6 flowchart nodes per scene.
The result lands in the editable JSON box — **nothing renders until you
click Render**, so you always review the script first. Command line version
(PowerShell, venv activated): `python app.py llm-test` and
`python app.py plan "How to build a PC"` (writes `explainer-plan.json`).

## Explainer input format

See `sample-explainer.json` — the editable "How to Build a PC" sample (budget → parts → compatibility → assembly → airflow → first boot). Change any text and re-render. Each scene: `heading` (big on screen),
`narration` (spoken + burned in as captions), `nodes` (flowchart boxes,
max 6, appear one by one). 4–6 scenes ≈ 45–75 seconds. Keep narration
sentences short; the built-in Windows voice sounds best that way.

## Honest limits

- **TTS quality:** Windows SAPI voices are clear but robotic. Upgrade path
  later: Piper (free, local, much better voices) — not bundled in v0.1.
- **GPU:** v0.2 encodes with CPU (libx264). Your 5070 Ti is not required;
  a 60s clip renders in well under a minute on your Ryzen. NVENC encoding
  is a possible v0.2 speed-up.
- **720p default** for speed; switch to 1080p in the dashboard for final
  renders.
- Renders run one at a time in the background (batch clips sequentially);
  the dashboard polls status and shows "Clip i of n" progress.
- No automatic thumbnails and no burned-in headlines, by design. Use the
  frame picker for a clean `thumbnail.jpg`, or make thumbnails with AI later.
- Audio-spike detection finds loud moments, not funny ones. You still pick.

## Troubleshooting

| Problem | Fix |
|---|---|
| `ffmpeg not found` | Reopen PowerShell after winget install; restart PC if PATH still stale. |
| Port 8765 busy | Another copy is running. Ctrl+C it, or close that window. |
| No narration audio | Check Windows Settings → Time & language → Speech has a voice installed; captions still render regardless. |
| Upload rejected | Only mp4/mov/mkv/webm/m4v, max 4 GB. |
| Page won't load | Confirm the PowerShell window still shows the server running and the URL is exactly `http://127.0.0.1:8765`. |

## Project structure

```
app.py                  thin entry point (python app.py serve)
studio/
  util.py               paths + shared helpers
  audio.py              loud-moment (audio spike) detection
  clip.py               clip package, batch render, thumbnail frame grab
  explainer.py          faceless animated explainer + PC-build sample
  llm.py                local-LLM planner (loopback endpoints only)
  dashboard.py          web UI (Gemini-reference layout, own theme)
  effects.py            manual filters/audio/captions/punch-in, MP3/GIF
  clirun.py             safeguarded FFmpeg CLI drawer runner
  server.py             loopback-only HTTP server (127.0.0.1:8765)
  cli.py                command-line commands
input/  output/         your videos in, rendered projects out
```

## Updating (any version)

Replace the **contents** of your `local-content-studio` folder with the new
zip's contents (now including the `studio\` folder). Keep your existing
`input\` and `output\` folders and your sibling `ffmpeg_env` untouched —
do not delete them. Then double-click `start.bat` as before and refresh the
dashboard with Ctrl+F5.
