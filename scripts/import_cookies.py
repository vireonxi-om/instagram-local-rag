#!/usr/bin/env python3
"""Import Instagram session cookies from your logged-in browser into an
instaloader session file. No password used — reuses the browser's trusted login.

Set IG_USER to your own logged-in account handle, and optionally IG_COOKIE_FILE
to your browser's cookie store path."""
import instaloader, browser_cookie3, os, sys

DATA = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))
IG_USER = os.environ.get("IG_USER")
COOKIE_FILE = os.path.expanduser(
    os.environ.get("IG_COOKIE_FILE", "~/.config/google-chrome/Default/Cookies")
)
if not IG_USER:
    print("[err] set IG_USER to your logged-in Instagram handle"); sys.exit(2)
SESSION = os.path.join(DATA, f"session-{IG_USER}")

print(f"[cookies] reading {COOKIE_FILE}")
cj = browser_cookie3.chrome(cookie_file=COOKIE_FILE, domain_name="instagram.com")
names = {c.name for c in cj}
print(f"[cookies] found: {sorted(names)}")
if "sessionid" not in names:
    print(f"[err] no sessionid cookie — is @{IG_USER} actually logged into instagram.com in that browser profile?")
    sys.exit(2)

L = instaloader.Instaloader(quiet=True)
L.context._session.cookies.update(cj)
try:
    who = L.test_login()
except Exception as e:
    who = None
    print(f"[warn] test_login raised: {e}")

if not who:
    print("[err] cookies present but session not valid/logged-in.")
    sys.exit(3)

print(f"[ok] logged in as: {who}")
L.context.username = who
L.save_session_to_file(SESSION)
print(f"[ok] session saved to {SESSION}")
