"""Local-LLM planner. Loopback endpoints only, no cloud."""
import json, urllib.error, urllib.request
from urllib.parse import urlparse
from .util import CONFIG_PATH

LLM_DEFAULTS = {"endpoint": "http://127.0.0.1:11434/v1", "model": "qwen3:8b", "api_key": ""}
PLAN_PROMPT = """You plan short faceless tutorial videos. Reply with ONLY valid JSON, no markdown fences, in exactly this shape:
{"title": "...", "comment": "one-line post caption", "hashtags": "word word", "voice_style": "calm tutorial",
 "scenes": [{"heading": "Step 1: ...", "narration": "...", "nodes": ["...", "..."]}]}
Rules:
- 5 to 7 scenes. Each scene: heading max 7 words, 3 to 6 flowchart nodes, each node max 6 words.
- Narration: calm tutorial style, simple beginner-friendly sentences, 15-22 words per scene.
- Definitions first: the first time a technical term appears, define it in plain words in the narration or node.
- Practical order a beginner can follow. No hype, no clickbait, no emojis.
Topic: {topic}
Audience: {audience}"""

def load_config():
    cfg = dict(LLM_DEFAULTS)
    if CONFIG_PATH.exists():
        try: cfg.update(json.loads(CONFIG_PATH.read_text(encoding="utf-8")))
        except Exception: pass
    return cfg

def save_config(data):
    cfg = load_config()
    for k in ("endpoint", "model"):
        if data.get(k): cfg[k] = str(data[k]).strip()
    if data.get("api_key"):  # write-only: blank means keep existing
        cfg["api_key"] = str(data["api_key"]).strip()
    validate_endpoint(cfg["endpoint"])
    CONFIG_PATH.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    return cfg

def validate_endpoint(endpoint):
    u = urlparse(endpoint or "")
    if u.scheme != "http" or u.hostname not in ("127.0.0.1", "localhost", "::1"):
        raise ValueError("Endpoint must be loopback http only, e.g. http://127.0.0.1:11434/v1 "
                         "(no cloud APIs in this tool).")
    return endpoint.rstrip("/")

def llm_request(path, payload=None, timeout=10):
    cfg = load_config()
    base = validate_endpoint(cfg["endpoint"])
    req = urllib.request.Request(base + path,
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Content-Type": "application/json",
                 **({"Authorization": f"Bearer {cfg['api_key']}"} if cfg.get("api_key") else {})},
        method="POST" if payload is not None else "GET")
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return json.loads(r.read().decode())
    except urllib.error.URLError as e:
        raise RuntimeError(f"Local model not reachable at {base} ({e.reason}). "
                           "Start Ollama/your local server, or edit scenes manually — "
                           "the tool still works without a model.")

def llm_test():
    cfg = load_config()
    data = llm_request("/models", timeout=8)
    models = [m.get("id") for m in data.get("data", []) if isinstance(m, dict)]
    return {"ok": True, "endpoint": cfg["endpoint"], "model": cfg["model"],
            "available_models": models[:20],
            "model_listed": cfg["model"] in models if models else None}

def normalize_spec(spec, topic):
    scenes = []
    for s in (spec.get("scenes") or [])[:8]:
        if not isinstance(s, dict): continue
        scenes.append({"heading": str(s.get("heading", "Step"))[:80],
                       "narration": str(s.get("narration", ""))[:400],
                       "nodes": [str(n)[:60] for n in (s.get("nodes") or [])][:6]})
    if not scenes:
        raise RuntimeError("Model returned no usable scenes. Try again or edit scenes manually.")
    return {"title": str(spec.get("title") or topic)[:100],
            "comment": str(spec.get("comment", ""))[:280],
            "hashtags": str(spec.get("hashtags", ""))[:120],
            "voice_style": "calm tutorial", "scenes": scenes}

def llm_plan(topic, audience="complete beginners"):
    cfg = load_config()
    data = llm_request("/chat/completions", {
        "model": cfg["model"], "temperature": 0.4,
        "messages": [{"role": "user",
                      "content": PLAN_PROMPT.replace("{topic}", topic).replace("{audience}", audience)}]},
        timeout=300)
    text = data["choices"][0]["message"]["content"]
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise RuntimeError("Model did not return JSON. Try again or edit scenes manually.")
    return normalize_spec(json.loads(text[start:end + 1]), topic)
