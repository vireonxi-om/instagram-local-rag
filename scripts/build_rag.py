#!/usr/bin/env python3
"""
Step 4: build the RAG index.
Merge caption + transcript + OCR per post -> chunk -> embed -> store
data/rag_index.json (chunks + vectors + metadata) and human-readable docs.

By default it indexes posts whose category is in KEEP_CATEGORIES (comma-separated,
default "keep"); set KEEP_CATEGORIES=* to index everything you classified.
"""
import os, glob, json, re, time, urllib.request

DATA = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))
MEDIA = os.path.join(DATA, "media")
CLASS = os.path.join(DATA, "classified2.jsonl")
OUT = os.path.join(DATA, "rag_index.json")
DOCS = os.path.join(DATA, "docs")           # human-readable merged docs
OLLAMA = os.environ.get("OLLAMA_URL", "http://localhost:11434") + "/api/embeddings"
EMBMODEL = os.environ.get("EMBED_MODEL", "nomic-embed-text")
os.makedirs(DOCS, exist_ok=True)

def log(m): print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)

def meta_by_shortcode():
    keep = os.environ.get("KEEP_CATEGORIES", "keep")
    keep_set = None if keep.strip() == "*" else {c.strip() for c in keep.split(",") if c.strip()}
    m = {}
    for line in open(CLASS):
        line = line.strip()
        if not line: continue
        o = json.loads(line)
        if keep_set is None or o.get("category") in keep_set:
            m[o["shortcode"]] = o
    return m

def read(p):
    try:
        return open(p).read().strip()
    except Exception:
        return ""

def chunk_text(text, size=900, overlap=150):
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= size:
        return [text] if text else []
    out, i = [], 0
    while i < len(text):
        out.append(text[i:i+size])
        i += size - overlap
    return out

def embed(text):
    body = json.dumps({"model": EMBMODEL, "prompt": text}).encode()
    req = urllib.request.Request(OLLAMA, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())["embedding"]

def main():
    meta = meta_by_shortcode()
    log(f"{len(meta)} undergrad posts")
    records = []
    for sc, o in meta.items():
        d = os.path.join(MEDIA, sc)
        caption = o.get("caption") or read(os.path.join(d, "caption.txt"))
        transcript = read(os.path.join(d, "transcript.txt"))
        ocr = read(os.path.join(d, "ocr.txt"))
        # build merged doc
        parts = [f"TOPIC: {o.get('topic','')}"]
        if caption: parts.append("CAPTION:\n" + caption)
        if transcript: parts.append("VIDEO TRANSCRIPT:\n" + transcript)
        if ocr: parts.append("SLIDE TEXT:\n" + ocr)
        doc = "\n\n".join(parts)
        # save readable doc
        with open(os.path.join(DOCS, f"{sc}.txt"), "w") as f:
            f.write(f"URL: {o.get('url')}\nDATE: {o.get('date')}\n\n{doc}")
        # chunk the searchable body (caption+transcript+ocr, not the TOPIC label)
        body = "\n".join(x for x in [caption, transcript, ocr] if x)
        for ci, ch in enumerate(chunk_text(body)):
            records.append({
                "shortcode": sc, "url": o.get("url"), "date": o.get("date"),
                "topic": o.get("topic"), "us": o.get("us"),
                "chunk_id": ci, "text": ch,
            })
    log(f"{len(records)} chunks to embed")
    for i, r in enumerate(records, 1):
        r["vec"] = embed(r["text"])
        if i % 50 == 0:
            log(f"embedded {i}/{len(records)}")
    with open(OUT, "w") as f:
        json.dump({"model": EMBMODEL, "records": records}, f)
    log(f"[done] wrote {OUT} ({len(records)} chunks, dim={len(records[0]['vec']) if records else 0})")

if __name__ == "__main__":
    main()
