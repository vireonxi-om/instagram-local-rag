#!/usr/bin/env python3
"""
Plan B: caption + metadata scrape via instagrapi (IG mobile private API).
Reuses sessionid cookie from Chrome (no password). NO media downloaded.
Resumable: appends JSONL, paginates, saves cursor, skips already-saved codes.
"""
import json, os, sys, time, random
import browser_cookie3
from instagrapi import Client

TARGET = os.environ.get("IG_TARGET")  # the public account to scrape, e.g. "natgeo"
DATA = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))
OUT = os.path.join(DATA, "captions.jsonl")
CURSOR_F = os.path.join(DATA, "cursor.txt")
# Path to your logged-in browser's cookie store (reused for the sessionid cookie).
# Override with IG_COOKIE_FILE. Default is a Chrome profile on Linux.
COOKIE_FILE = os.path.expanduser(
    os.environ.get("IG_COOKIE_FILE", "~/.config/google-chrome/Default/Cookies")
)
if not TARGET:
    raise SystemExit("[err] set IG_TARGET to the account handle you want to scrape")

def log(m): print(m, flush=True)

def load_done():
    done = set()
    if os.path.exists(OUT):
        with open(OUT) as f:
            for line in f:
                try: done.add(json.loads(line)["shortcode"])
                except: pass
    return done

def get_sessionid():
    cj = browser_cookie3.chrome(cookie_file=COOKIE_FILE, domain_name="instagram.com")
    for c in cj:
        if c.name == "sessionid":
            return c.value
    raise SystemExit("[err] no sessionid cookie found")

def main():
    sid = get_sessionid()
    cl = Client()
    cl.delay_range = [2, 5]           # gentle built-in delays
    cl.login_by_sessionid(sid)
    log(f"[auth] logged in via sessionid as user_id={cl.user_id}")

    uid = cl.user_id_from_username(TARGET)
    info = cl.user_info(uid)
    log(f"[profile] {TARGET}: id={uid} media_count={info.media_count}")

    done = load_done()
    log(f"[resume] already have {len(done)} posts")

    cursor = None
    if os.path.exists(CURSOR_F):
        cursor = open(CURSOR_F).read().strip() or None
        if cursor: log(f"[resume] cursor present")

    saved = 0
    with open(OUT, "a") as out:
        while True:
            try:
                medias, cursor = cl.user_medias_paginated(uid, 30, end_cursor=cursor or "")
            except Exception as e:
                log(f"[warn] page fetch failed: {e} -- backoff 20s")
                time.sleep(20)
                continue
            if not medias:
                log("[done] no more media")
                break
            for m in medias:
                if m.code in done:
                    continue
                mt = {1: "photo", 2: "video", 8: "album"}.get(int(m.media_type), str(m.media_type))
                rec = {
                    "shortcode": m.code,
                    "pk": str(m.pk),
                    "date": m.taken_at.isoformat() if m.taken_at else None,
                    "media_type": mt,
                    "is_video": int(m.media_type) == 2 or bool(getattr(m, "video_url", None)),
                    "slides": len(m.resources) if m.resources else 1,
                    "likes": m.like_count,
                    "comments": m.comment_count,
                    "caption": m.caption_text or "",
                    "url": f"https://www.instagram.com/p/{m.code}/",
                }
                out.write(json.dumps(rec, ensure_ascii=False) + "\n")
                out.flush()
                done.add(m.code)
                saved += 1
            with open(CURSOR_F, "w") as cf:
                cf.write(cursor or "")
            log(f"[progress] saved {saved} new (total {len(done)}) cursor={'yes' if cursor else 'END'}")
            if not cursor:
                log("[done] reached end of feed")
                break
            time.sleep(random.uniform(2, 4))
    log(f"[done] saved {saved} new posts this run; total {len(done)}")

if __name__ == "__main__":
    main()
