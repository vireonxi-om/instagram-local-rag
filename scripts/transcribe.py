#!/usr/bin/env python3
"""
Step 3b: transcribe downloaded videos with faster-whisper. Resumable: writes
<postdir>/transcript.txt.

Defaults to CPU int8 (fast enough for short clips and works everywhere). Set
WHISPER_DEVICE=cuda + WHISPER_COMPUTE=float16 if you have a working CUDA build.
Model size via WHISPER_MODEL (default small.en).

Note: some newer GPUs (e.g. Blackwell) may lack a matching cuBLAS build for
faster-whisper; CPU int8 is the safe default.
"""
import os, glob, time, json
from faster_whisper import WhisperModel

DATA = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))
MEDIA = os.path.join(DATA, "media")
WMODEL = os.environ.get("WHISPER_MODEL", "small.en")
WDEVICE = os.environ.get("WHISPER_DEVICE", "cpu")
WCOMPUTE = os.environ.get("WHISPER_COMPUTE", "int8")

def log(m): print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)

def main():
    vids = sorted(glob.glob(os.path.join(MEDIA, "*", "*.mp4")))
    log(f"loading model {WMODEL} ({WDEVICE}/{WCOMPUTE})...")
    model = WhisperModel(WMODEL, device=WDEVICE, compute_type=WCOMPUTE)
    log(f"{len(vids)} videos found")
    done = skip = 0
    for i, v in enumerate(vids, 1):
        d = os.path.dirname(v)
        out = os.path.join(d, "transcript.txt")
        if os.path.exists(out) and os.path.getsize(out) > 0:
            skip += 1; continue
        try:
            segs, info = model.transcribe(v, language="en", vad_filter=True)
            txt = " ".join(s.text.strip() for s in segs).strip()
            with open(out, "w") as f:
                f.write(txt)
            done += 1
            log(f"{i}/{len(vids)} OK {os.path.basename(d)} ({info.duration:.0f}s) chars={len(txt)}")
        except Exception as e:
            log(f"{i}/{len(vids)} ERR {os.path.basename(d)}: {str(e)[:80]}")
    log(f"[done] transcribed={done} skipped={skip} total={len(vids)}")

if __name__ == "__main__":
    main()
