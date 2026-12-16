"""Command-line entry: serve / clip / explainer / spikes / plan / llm-test."""
import argparse, json, sys
from pathlib import Path
from .audio import audio_spikes
from .clip import render_clip
from .effects import export_gif, extract_audio
from .explainer import render_explainer
from .llm import llm_plan, llm_test
from .server import serve

def main():
    ap = argparse.ArgumentParser(description="FFmpeg Studio Local v0.5")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("serve")
    e = sub.add_parser("explainer"); e.add_argument("json_file"); e.add_argument("--quality", default="720")
    c = sub.add_parser("clip"); c.add_argument("--input", required=True)
    c.add_argument("--start", type=float, default=0); c.add_argument("--end", type=float, required=True)
    c.add_argument("--comment", default="")
    c.add_argument("--credit", default=""); c.add_argument("--hashtags", default="")
    c.add_argument("--quality", default="720")
    c.add_argument("--formats", default="9x16",
                   help="comma list: 9x16 (default), 16x9, or both")
    c.add_argument("--effects-json", default=None,
                   help='manual effects JSON, e.g. {"speed":1.5,"volume":80}')
    for name in ("extract-audio", "gif"):
        x = sub.add_parser(name); x.add_argument("--input", required=True)
        x.add_argument("--start", type=float, default=0)
        x.add_argument("--end", type=float, required=True)
        x.add_argument("--effects-json", default=None)
    s = sub.add_parser("spikes"); s.add_argument("--input", required=True)
    sub.add_parser("llm-test")
    pl = sub.add_parser("plan"); pl.add_argument("topic")
    pl.add_argument("--audience", default="complete beginners")
    pl.add_argument("--out", default="explainer-plan.json")
    a = ap.parse_args()
    try:
        dispatch(a)
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr); sys.exit(1)

def dispatch(a):
    if a.cmd == "explainer":
        print(render_explainer(json.loads(Path(a.json_file).read_text(encoding="utf-8")), a.quality))
    elif a.cmd == "clip":
        print(render_clip(a.input, a.start, a.end, a.comment, a.credit, a.hashtags, a.quality,
                          formats=tuple(f.strip() for f in a.formats.split(",") if f.strip()),
                          effects=json.loads(a.effects_json) if a.effects_json else None))
    elif a.cmd == "llm-test":
        print(json.dumps(llm_test(), indent=2))
    elif a.cmd == "plan":
        spec = llm_plan(a.topic, a.audience)
        Path(a.out).write_text(json.dumps(spec, indent=2), encoding="utf-8")
        print(f"Wrote {a.out} — review/edit it, then: python app.py explainer {a.out}")
    elif a.cmd in ("extract-audio", "gif"):
        fn = extract_audio if a.cmd == "extract-audio" else export_gif
        print(fn(a.input, a.start, a.end,
                 effects=json.loads(a.effects_json) if a.effects_json else None))
    elif a.cmd == "spikes":
        print(json.dumps(audio_spikes(a.input), indent=2))
    else:
        serve()
