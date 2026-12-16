#!/usr/bin/env python3
"""FFmpeg Studio Local v0.5 (Local Content Studio) — thin entry point.

Real code lives in the studio/ package next to this file:
  studio/util.py       paths + shared helpers
  studio/audio.py      loud-moment (audio spike) detection
  studio/clip.py       clip package + batch rendering
  studio/explainer.py  faceless animated explainer
  studio/llm.py        local-LLM planner (loopback only)
  studio/dashboard.py  web UI (Manual/AI/Filters/Explainer/Queue/Gallery)
  studio/effects.py    manual editing effects (speed, captions, punch-in...)
  studio/server.py     loopback-only HTTP server (127.0.0.1:8765)
  studio/cli.py        command-line commands

Usage unchanged:  python app.py serve   (or double-click start.bat)
Requires: Python 3.11+, ffmpeg/ffprobe on PATH, Pillow (pip). No cloud.
"""
from studio.cli import main

if __name__ == "__main__":
    main()
