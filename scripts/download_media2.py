#!/usr/bin/env python3
"""
Step 3: download media for the posts you kept after classification, via instagrapi.
(instaloader's GraphQL path is unreliable; instagrapi's mobile private API + a
reused browser sessionid cookie is the dependable route.) Paced + resumable.
Media -> data/media/<shortcode>/  (video.mp4 / photo.jpg / album slides).
Caption saved as caption.txt for the RAG step.

By default this downloads posts whose classified category is in KEEP_CATEGORIES
(comma-separated env, defaults to "keep"). Set KEEP_CATEGORIES=* to download all.
"""
import json, os, time, random, sys, traceback
import browser_cookie3
from instagrapi import Client

DATA = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))
SRC = os.path.join(DATA, "classified2.jsonl")
MEDIA = os.path.join(DATA, "media")
COOKIE_FILE = os.path.expanduser(
    os.environ.get("IG_COOKIE_FILE", "~/.config/google-chrome/Default/Cookies")
)
os.makedirs(MEDIA, exist_ok=True)

def log(m): print(f"[{time.strftime('%H:%M:%S')}] {m}", flush=True)

def get_sessionid():
    cj = browser_cookie3.chrome(cookie_file=COOKIE_FILE, domain_name="instagram.com")
    for c in cj:
        if c.name == "sessionid":
            return c.value
    raise SystemExit("no sessionid cookie")

def targets():
    keep = os.environ.get("KEEP_CATEGORIES", "keep")
    keep_set = None if keep.strip() == "*" else {c.strip() for c in keep.split(",") if c.strip()}
    out = []
    for line in open(SRC):
        line = line.strip()
        if not line: continue
        o = json.loads(line)
        if keep_set is None or o.get("category") in keep_set:
            out.append(o)
    return out

def has_media(d):
    if not os.path.isdir(d): return False
    for f in os.listdir(d):
        if f.lower().endswith((".mp4", ".jpg", ".jpeg", ".png", ".webp")):
            return True
    return False

def main():
    cl = Client(); cl.delay_range = [2, 5]
    cl.login_by_sessionid(get_sessionid())
    log(f"logged in user_id={cl.user_id}")

    posts = targets()
    todo = [p for p in posts if not has_media(os.path.join(MEDIA, p["shortcode"]))]
    log(f"{len(posts)} selected posts, {len(posts)-len(todo)} already downloaded, {len(todo)} to go")

    ok = err = 0
    for i, p in enumerate(todo, 1):
        sc = p["shortcode"]; pk = p.get("pk")
        d = os.path.join(MEDIA, sc); os.makedirs(d, exist_ok=True)
        # save caption for RAG
        try:
            with open(os.path.join(d, "caption.txt"), "w") as f:
                f.write(p.get("caption") or "")
        except Exception:
            pass
        try:
            info = cl.media_info(pk)
            mt = info.media_type
            if mt == 2:
                cl.video_download(pk, folder=d)
            elif mt == 1:
                cl.photo_download(pk, folder=d)
            elif mt == 8:
                cl.album_download(pk, folder=d)
            else:
                raise Exception(f"unknown media_type {mt}")
            ok += 1
            log(f"{i}/{len(todo)} OK {sc} type={mt}")
        except Exception as e:
            err += 1
            log(f"{i}/{len(todo)} ERR {sc}: {str(e)[:90]}")
            time.sleep(random.uniform(20, 45))   # back off on error
        time.sleep(random.uniform(4, 9))          # normal pacing
        if i % 25 == 0:
            log(f"--- checkpoint {i}/{len(todo)} ok={ok} err={err} ---")
    log(f"[done] ok={ok} err={err} attempted={len(todo)}")

if __name__ == "__main__":
    main()
