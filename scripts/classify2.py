#!/usr/bin/env python3
"""
Step 2: classify every caption into a single CATEGORY enum (+ optional flags)
with a local LLM via ollama, so you can keep the posts you care about and drop
noise before the expensive media/transcribe/OCR steps.

Resumable: writes data/classified2.jsonl, skips shortcodes already done.

The classification taxonomy lives in a prompt file so you can tailor it to any
account. Point CLASSIFY_PROMPT at your own; it defaults to the study-abroad
example under prompts/. The prompt must instruct the model to return compact
JSON with at least a "category" field.
"""
import json, os, urllib.request

DATA = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))
PROMPTS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "prompts"))
IN = os.path.join(DATA, "captions.jsonl")
OUT = os.path.join(DATA, "classified2.jsonl")
OLLAMA = os.environ.get("OLLAMA_URL", "http://localhost:11434") + "/api/generate"
MODEL = os.environ.get("CLASSIFY_MODEL", "llama3.1:latest")
PROMPT_FILE = os.environ.get("CLASSIFY_PROMPT", os.path.join(PROMPTS, "classify.example.txt"))

with open(PROMPT_FILE) as f:
    SYS = f.read().strip()

def load_done():
    done = set()
    if os.path.exists(OUT):
        for line in open(OUT):
            try: done.add(json.loads(line)["shortcode"])
            except: pass
    return done

def classify(caption):
    prompt = SYS + "\n\nCAPTION:\n" + caption[:1500] + "\n\nJSON:"
    body = json.dumps({
        "model": MODEL, "prompt": prompt, "stream": False,
        "format": "json", "options": {"temperature": 0}
    }).encode()
    req = urllib.request.Request(OLLAMA, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        resp = json.loads(r.read())
    return json.loads(resp["response"])

def main():
    done = load_done()
    rows = [json.loads(l) for l in open(IN)]
    todo = [r for r in rows if r["shortcode"] not in done]
    print(f"[classify2] {len(rows)} total, {len(done)} done, {len(todo)} to do", flush=True)
    counts = {}
    with open(OUT, "a") as out:
        for i, r in enumerate(todo, 1):
            try:
                c = classify(r["caption"])
                cat = c.get("category", "other")
            except Exception as e:
                cat = "ERROR"; c = {"topic": "", "reason": str(e)[:40]}
            # Merge the full classification result: keep "category" plus whatever
            # extra fields the prompt asked the model to return (topic, flags, etc.).
            rec = {**r, **c, "category": cat}
            out.write(json.dumps(rec, ensure_ascii=False) + "\n"); out.flush()
            counts[cat] = counts.get(cat, 0) + 1
            if i % 50 == 0:
                print(f"[progress] {i}/{len(todo)} | {counts}", flush=True)
    print(f"[done] {len(todo)} classified | {counts}", flush=True)

if __name__ == "__main__":
    main()
