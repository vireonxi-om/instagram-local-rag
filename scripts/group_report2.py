#!/usr/bin/env python3
"""
Optional: build a human-readable Markdown index of the classified posts,
grouped by category (and, for the largest category, sub-bucketed by topic).

The sub-bucket keyword map in sub() is tuned for the study-abroad example
taxonomy; edit it (or ignore it) for your own account. Title/output come from
IG_TARGET so the report is neutral for any account.
"""
import json, os, re, collections

DATA = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))
SRC = os.path.join(DATA, "classified2.jsonl")
ACCOUNT = os.environ.get("IG_TARGET", "account")
OUT = os.path.join(DATA, f"{ACCOUNT}-grouped.md")

CAT_TITLE = {
    "undergrad_advice": "UNDERGRAD ADVICE (for you)",
    "grad_advice": "Grad / MBA / Masters advice (not undergrad)",
    "testimonial_admit": "Testimonials / admits / congrats",
    "promo": "Promo / sales / hiring",
    "other": "Other / filler / memes",
    "ERROR": "Errors",
}
CAT_ORDER = ["undergrad_advice", "grad_advice", "testimonial_admit", "promo", "other", "ERROR"]

# sub-buckets inside undergrad_advice, by topic keywords
def sub(topic):
    t = (topic or "").lower()
    def has(*k): return any(x in t for x in k)
    if has("scholarship", "financial aid", "funding", "fund"): return "Scholarships & Financial Aid"
    if has("essay", "personal statement", "sop", "supplement"): return "Essays / Personal Statement / SOP"
    if has("extracurric", "activit", "profile", "resume", "leadership", "project", "portfolio"): return "Extracurriculars, Profile & Resume"
    if has("test", "sat", "act", "ap ", "ielts", "toefl", "score"): return "Standardized Tests"
    if has("college", "major", "school", "university", "choos", "fit", "list"): return "Choosing Colleges & Majors"
    if has("deadline", "timeline", "process", "strategy", "common app", "app type", "plan", "prep", "apply"): return "Application Strategy, Process & Deadlines"
    if has("recommend", "lor", "letter"): return "Recommendation Letters"
    if has("interview"): return "Interview Prep"
    if has("waitlist", "defer", "transfer", "gap"): return "Waitlist / Deferral / Transfer / Gap"
    if has("mistake"): return "Common Mistakes"
    return "General undergrad advice"

def summ(caption):
    if not caption: return "(no caption)"
    lines = [l.strip() for l in caption.splitlines() if l.strip()]
    first = lines[0] if lines else caption.strip()
    first = re.sub(r"\[.*?\]", "", first).replace("**", "").strip()
    if len(first) > 150: first = first[:147] + "..."
    return first or "(caption)"

rows = []
for line in open(SRC):
    line = line.strip()
    if line: rows.append(json.loads(line))

by_cat = collections.defaultdict(list)
for o in rows:
    by_cat[o.get("category", "other")].append(o)

with open(OUT, "w") as out:
    out.write(f"# @{ACCOUNT} — full post index (transparent grouping)\n\n")
    out.write(f"Total posts: **{len(rows)}**. Every post has a real category. "
              "Undergrad advice is broken into sub-topics up top.\n\n")
    out.write("## Category counts\n\n")
    for c in CAT_ORDER:
        if by_cat.get(c):
            us = sum(1 for o in by_cat[c] if o.get("us"))
            out.write(f"- {CAT_TITLE.get(c,c)}: **{len(by_cat[c])}**"
                      + (f"  (US-specific: {us})" if c in ('undergrad_advice','grad_advice') else "") + "\n")
    out.write("\n---\n\n")

    # undergrad first, sub-grouped
    if by_cat.get("undergrad_advice"):
        out.write(f"# {CAT_TITLE['undergrad_advice']}  ({len(by_cat['undergrad_advice'])})\n\n")
        subs = collections.defaultdict(list)
        for o in by_cat["undergrad_advice"]:
            subs[sub(o.get("topic"))].append(o)
        for s in sorted(subs, key=lambda k: -len(subs[k])):
            posts = sorted(subs[s], key=lambda x: x.get("date",""), reverse=True)
            out.write(f"## {s}  ({len(posts)})\n\n")
            for o in posts:
                d = (o.get("date") or "")[:10]
                usflag = " 🇺🇸" if o.get("us") else ""
                out.write(f"- [{d}]{usflag} {summ(o.get('caption'))}  \n  {o.get('url')}\n")
            out.write("\n")
        out.write("\n---\n\n")

    # remaining categories, flat, newest first
    for c in CAT_ORDER:
        if c == "undergrad_advice" or not by_cat.get(c): continue
        posts = sorted(by_cat[c], key=lambda x: x.get("date",""), reverse=True)
        out.write(f"# {CAT_TITLE.get(c,c)}  ({len(posts)})\n\n")
        for o in posts:
            d = (o.get("date") or "")[:10]
            out.write(f"- [{d}] {summ(o.get('caption'))}  \n  {o.get('url')}\n")
        out.write("\n")

print("wrote", OUT, "posts", len(rows))
