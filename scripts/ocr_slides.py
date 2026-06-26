#!/usr/bin/env python3
"""
Step 3c: OCR carousel/photo slide images with a local vision model via ollama.
Many advice-account carousels are text-on-image; this extracts that text.
Resumable: writes <postdir>/ocr.txt (concatenated per-slide text for the post).
"""
import os, glob, time, json, base64, urllib.request

DATA = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))
MEDIA = os.path.join(DATA, "media")
OLLAMA = os.environ.get("OLLAMA_URL", "http://localhost:11434") + "/api/generate"
MODEL = os.environ.get("OCR_MODEL", "qwen2.5vl:7b")
PROMPT = ("Extract ALL text visible in this image exactly as written, including "
          "headings, body text, and captions. Output only the text, no commentary. "
          "If the image has no readable text, output: (no text)")

def log(m): print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)

def ocr(path):
    with open(path, "rb") as f:
        b64 = base64.b64encode(f.read()).decode()
    body = json.dumps({
        "model": MODEL, "prompt": PROMPT, "images": [b64],
        "stream": False, "options": {"temperature": 0}
    }).encode()
    req = urllib.request.Request(OLLAMA, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        return json.loads(r.read())["response"].strip()

def main():
    postdirs = sorted(glob.glob(os.path.join(MEDIA, "*")))
    todo = []
    for d in postdirs:
        if not os.path.isdir(d): continue
        imgs = sorted(glob.glob(os.path.join(d, "*.jpg")) +
                      glob.glob(os.path.join(d, "*.jpeg")) +
                      glob.glob(os.path.join(d, "*.png")) +
                      glob.glob(os.path.join(d, "*.webp")))
        if not imgs: continue
        out = os.path.join(d, "ocr.txt")
        if os.path.exists(out) and os.path.getsize(out) > 0: continue
        todo.append((d, imgs))
    log(f"{len(todo)} posts with slides to OCR")
    done = 0
    for i, (d, imgs) in enumerate(todo, 1):
        parts = []
        for j, img in enumerate(imgs, 1):
            try:
                t = ocr(img)
                if t and t.lower() != "(no text)":
                    parts.append(f"[slide {j}] {t}")
            except Exception as e:
                log(f"  slide err {os.path.basename(img)}: {str(e)[:60]}")
        with open(os.path.join(d, "ocr.txt"), "w") as f:
            f.write("\n".join(parts))
        done += 1
        log(f"{i}/{len(todo)} OK {os.path.basename(d)} slides={len(imgs)} chars={sum(len(p) for p in parts)}")
    log(f"[done] ocr_posts={done}")

if __name__ == "__main__":
    main()
