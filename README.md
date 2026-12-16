# FFmpeg Studio Local — built by Devesh

A local-first content studio for your own PC: clip videos manually or by
loud-moment detection, apply filters and audio edits, render vertical clips
for Shorts/Reels/X, generate faceless animated explainers, and post manually
with ready-made post text.

No accounts, no API keys, no subscriptions, no cloud uploads. The dashboard
runs only on your machine at **http://127.0.0.1:8765** and drives your local
FFmpeg install. Python standard library + Pillow + FFmpeg — no Node, no
build step.

![FFmpeg Studio Local dashboard overview](docs/images/dashboard-overview.svg)

*Dashboard illustration: header with Upload Source Video, FFmpeg CLI and Logs
buttons; left navigation; preview with timeline; inspector with formats and
thumbnail filmstrip; render queue with progress.*

![Workflow: upload, clip, filters, render queue, post](docs/images/workflow.svg)

## Features

- **Manual Clipper** — trim with mm:ss in/out points, preview player with
  waveform timeline, format checkboxes (**9:16 vertical on by default**,
  16:9 landscape optional), 720p/1080p quality, post text, **Render clip**,
  **Extract audio only (MP3)**, **Export GIF** (max 30 s).
- **AI Auto Clipper** — **Find loud moments** scans the audio, previews each
  suggested clip in place, and batch-renders the ones you tick. One combined
  `posts.txt` per clip plus `posts-all.txt` for the batch.
- **Filters & Audio** — speed/slow-motion (0.25x–2x, audio tempo corrected,
  optional smooth slow-motion), volume/mute/fades/loudness normalize,
  brightness/contrast/saturation, video fades, flip/rotate/reverse,
  blurred-background vs crop-fill, crop/zoom, **zoom punch-in**, text
  overlay, and **burned-in captions** (typed timed lines or an `.srt` file).
  All optional; defaults change nothing.
- **Faceless Explainer** — animated flowchart scenes with burned-in captions
  and calm tutorial narration from the built-in Windows voice. No camera, no
  recording. Optional scene planning with a **local** LLM (Ollama or a
  Basalt/llama.cpp server on loopback; cloud endpoints are rejected).
- **Render Queue** — every clip as a table row: name, source range, format,
  status (queued / rendering % / done / error), size, with preview, download,
  project ZIP, and delete actions.
- **Gallery** — all projects in `output/`, newest first, playable previews,
  per-file downloads, **Download all (ZIP)**.
- **FFmpeg CLI drawer** — click **FFmpeg CLI** in the header to see the exact
  command your current settings will run. It is editable and copyable, and
  **Run in FFmpeg** executes it against real FFmpeg with safeguards (below).
- **Logs sheet** — click **Logs** (next to FFmpeg CLI) to expand timestamped
  status/job history with Copy/Clear and an error badge. Nothing clutters the
  bottom of the page.
- **Thumbnail filmstrip** — 12 frames sampled across the source video; click
  one to save a clean vertical `thumbnail.jpg` (1080×1920, no text). No
  auto-thumbnails and no burned-in headlines, by design.
- **Sticky progress bar** — percentage, elapsed time, and ETA stay visible at
  the top during uploads and renders.

## Requirements

| Requirement | Notes |
|---|---|
| Windows 10/11 | Primary target; narration uses the built-in Windows voice |
| Python 3.11+ | `python --version` to check |
| FFmpeg (essentials build is enough) | Must include `ffmpeg` and `ffprobe` on PATH |
| Pillow | Only Python dependency, installed into the venv |

A GPU is not required: encoding is CPU `libx264`. 720p is the fast default;
switch to 1080p for final renders.

## Install

### Option A — `install.bat` (simplest)

1. Clone or download this repo, e.g. to `D:\SOFTWARE\FFMPEG\local-content-studio`.
2. Double-click **`install.bat`**. It checks for Python and FFmpeg (installs
   them via winget if missing — if it does, close the window and run it again
   so Windows picks up the new PATH), creates the `ffmpeg_env` environment,
   and installs Pillow.
3. Double-click **`start.bat`** and open **http://127.0.0.1:8765**.

### Option B — manual setup (Lord's layout)

FFmpeg installed manually (e.g. the gyan.dev
`ffmpeg-release-essentials.zip` extracted to `D:\SOFTWARE\FFMPEG\`, with
`D:\SOFTWARE\FFMPEG\bin` added to PATH), the studio folder beside it, and the
Python environment as a **sibling** folder:

```
D:\SOFTWARE\FFMPEG\
  bin\                    ffmpeg.exe, ffprobe.exe, ffplay.exe
  ffmpeg_env\             Python venv (sibling of the studio)
  local-content-studio\   this repo
```

Terminal: **Windows PowerShell (normal, not Administrator)**.

```powershell
cd D:\SOFTWARE\FFMPEG
python -m venv ffmpeg_env
.\ffmpeg_env\Scripts\Activate.ps1
pip install -r .\local-content-studio\requirements.txt
ffmpeg -version          # verify FFmpeg is on PATH
```

If PowerShell blocks `Activate.ps1` (execution policy), run once:
`Set-ExecutionPolicy -Scope CurrentUser RemoteSigned`, then activate again.

A `.venv` folder inside the studio folder also works. `start.bat` looks for,
in order: `.venv\`, `ffmpeg_env\` inside the folder, then `..\ffmpeg_env\`
(one level up, the sibling layout) — and prints which Python it picked.

## Run

Double-click **`start.bat`**, then open **http://127.0.0.1:8765**.
Stop with **Ctrl+C** in the studio window.

Or from PowerShell (venv activated):

```powershell
cd D:\SOFTWARE\FFMPEG\local-content-studio
python app.py serve
```

Uploads land in `input\`; renders land in `output\<source-name>-<timestamp>\`.
After updating the code (`git pull`), restart the studio and refresh the
browser with **Ctrl+F5**. Keep your `input\`, `output\`, and `ffmpeg_env`
folders — updates never need them deleted.

## Usage

Upload once with **Upload Source Video** in the header — Manual Clipper,
AI Auto Clipper, and Filters & Audio share the same source. The header shows
filename, resolution, duration, fps, and size (via ffprobe).

### Manual Clipper

1. Scrub the preview, set in/out (mm:ss), pick formats — 9:16 for
   Shorts/Reels/X, add 16:9 only when you need landscape.
2. Optionally pick a thumbnail frame from the filmstrip.
3. Add comment/credit/hashtags for `posts.txt`, then **Render clip**.
   Or use **Extract audio only (MP3)** / **Export GIF** instead.

### AI Auto Clipper

1. **Find loud moments** — audio-spike detection suggests clip ranges.
2. Preview each suggestion, adjust start/end, tick the good ones.
3. **Render selected clips (batch)**. Progress shows clip *i* of *n* with
   percentage and ETA in the sticky bar and Render Queue.

Detection finds *loud* moments, not funny ones — you still pick.

### Filters & Audio

Set any look/sound edits here; they apply when you render from Manual
Clipper. Captions: type lines as `start-end text` (seconds or mm:ss,
relative to clip start) or upload an `.srt` (source-video times). There is
no auto-transcription. **Reset filters** restores defaults.

### Faceless Explainer

Give it a title and scenes (heading + narration + flowchart nodes), or
generate a scene plan with your local model, review/edit the JSON, then
render. Outputs 16:9 and 9:16 MP4s, thumbnail, script, and post text.
Start from `sample-explainer.json` ("How to Build a PC").

Local model setup: run Ollama (`ollama pull qwen3:8b`, `ollama serve`) and
use preset **Ollama** (`http://127.0.0.1:11434/v1`), or point the
**Basalt / llama.cpp** preset at your loopback server
(e.g. `http://127.0.0.1:8081/v1`). Save, **Test connection**, generate,
review — nothing renders until you click Render. If your server needs an API
key it is stored only in `config.json` on your PC; never share that file.

### Render Queue & Gallery

Queue rows preview, download, ZIP, or delete individual clips; the queue
rebuilds from `output/` on load. Gallery lists whole projects with
**Download all (ZIP)**. Post manually: copy your section from `posts.txt`
(or `posts-all.txt`), attach the matching MP4.

Batch output layout:

```
output/<source-name>-<timestamp>/
  clip-01/  clip-9x16.mp4  [clip-16x9.mp4 if ticked]  posts.txt  clip.json  [thumbnail.jpg]
  clip-02/  ...
  posts-all.txt    (every clip's posts.txt combined)
  manifest.json
```

### FFmpeg CLI drawer

The drawer shows the exact generated command, updating live as you change
range/formats/filters. Edit it, copy it, or **Run in FFmpeg** after the
confirmation prompt; output and progress stream in the drawer and the job
appears in the Render Queue.

Safeguards, enforced server-side: FFmpeg binary only, **no shell**, inputs
must exist under `input/`, outputs are written to a fresh
`output/cli-<timestamp>/` folder, and absolute paths, traversal, shell
metacharacters, protocols, and file-reading filters are rejected with a
clear error. Note: text/caption overlay PNGs are generated during a Manual
render, so a CLI command referencing `output/_overlay*.png` only runs if
that file exists.

### Command line (optional, same engine)

```powershell
python app.py explainer sample-explainer.json
python app.py clip --input input\my-stream.mp4 --start 120 --end 165 `
  --comment "Watch till the end." --hashtags "gaming clips"
python app.py spikes --input input\my-stream.mp4
python app.py llm-test
python app.py plan "How to build a PC"
```

## Privacy & security

![Local-only architecture: browser UI, Python server on 127.0.0.1, FFmpeg and optional local LLM](docs/images/architecture.svg)

- The server binds **127.0.0.1 only** — reachable from this PC, not your
  LAN, not the internet. Do not port-forward it; do not change the bind
  address.
- No secrets, no logins, no telemetry; nothing leaves the machine. The
  explainer planner accepts loopback LLM endpoints only.
- Verify while it runs (PowerShell): `netstat -ano | findstr 8765` should
  show `127.0.0.1:8765` and nothing like `0.0.0.0:8765`.

**Rights note:** only clip content you recorded or have permission to reuse.
Adding commentary does not by itself make reposting someone else's stream
copyright-safe.

## Troubleshooting

| Problem | Fix |
|---|---|
| `ConnectionResetError [WinError 10054]` / `KeyboardInterrupt` when stopping | Harmless. Ctrl+C stops the server; the browser closing its connection mid-transfer logs this. Your files are fine — start again with `start.bat`. |
| `ffmpeg not found` | Reopen PowerShell after installing FFmpeg so PATH refreshes; verify `ffmpeg -version`. Check `bin\` is on PATH in the manual layout. |
| Python environment not found | `start.bat` prints what it looked for: create `ffmpeg_env` (sibling or inside) or `.venv`, per Install. |
| Port 8765 busy | Another copy of the studio is running. Ctrl+C it, or close that window. |
| Upload does nothing / rejected | Only mp4/mov/mkv/webm/m4v, max 4 GB. Check the **Logs** sheet for the exact error. |
| Page won't load | Confirm the studio window still shows the server running and the URL is exactly `http://127.0.0.1:8765`; hard-refresh with Ctrl+F5 after updates. |
| No narration audio | Check Windows Settings → Time & language → Speech has a voice installed; captions still render regardless. |
| Slow render | Use 720p, 9:16 only, and avoid smooth slow-motion/reverse on long clips — those are the expensive effects. |

## Project structure

```
app.py                  thin entry point (python app.py serve)
start.bat               launcher (finds .venv / ffmpeg_env, sibling-aware)
install.bat             one-time setup helper
ffmpeg-recipes.ps1      standalone PowerShell FFmpeg recipes
sample-explainer.json   "How to Build a PC" explainer sample
config.example.json     local-LLM endpoint/model template
docs/images/            README illustrations (SVG)
studio/
  dashboard.py          web UI (header, nav, drawers, queue, gallery)
  server.py             loopback-only HTTP server (127.0.0.1:8765)
  clip.py               clip package, batch render, thumbnail grab
  effects.py            filters/audio/captions/punch-in, MP3/GIF
  audio.py              loud-moment (audio spike) detection
  explainer.py          faceless animated explainer renderer
  llm.py                local-LLM planner (loopback endpoints only)
  clirun.py             safeguarded FFmpeg CLI drawer runner
  cli.py                command-line commands
  util.py               paths + shared helpers
input/  output/         your videos in, rendered projects out
```

## Roadmap

- **Phase 2:** live YouTube/Kick watching with near-real-time moment
  detection during a stream. Deliberately not in v0.5: prove the
  clip + batch + queue loop on local files first.
- Better narration voices (e.g. Piper, free and local) to replace the
  robotic Windows SAPI voice.
- Optional NVENC hardware encoding for faster renders.

## License

See [LICENSE](LICENSE).
