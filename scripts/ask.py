#!/usr/bin/env python3
"""
Step 6: query the RAG. Usage: python ask.py "your question"
Embeds the query -> cosine top-k chunks -> a local LLM answers ONLY from the
retrieved context and cites the source posts.

The account name shown in the grounding prompt is taken from IG_TARGET so the
answer style stays neutral for any account.
"""
import os, sys, json, math, urllib.request

DATA = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "data"))
IDX = os.path.join(DATA, "rag_index.json")
OLLAMA = os.environ.get("OLLAMA_URL", "http://localhost:11434")
EMB = OLLAMA + "/api/embeddings"
GEN = OLLAMA + "/api/generate"
EMBMODEL = os.environ.get("EMBED_MODEL", "nomic-embed-text")
GENMODEL = os.environ.get("GEN_MODEL", "llama3.1:latest")
ACCOUNT = os.environ.get("IG_TARGET", "the source account")
TOPK = int(os.environ.get("TOPK", "8"))

def embed(text):
    body = json.dumps({"model": EMBMODEL, "prompt": text}).encode()
    req = urllib.request.Request(EMB, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())["embedding"]

def cos(a, b):
    d = sum(x*y for x, y in zip(a, b))
    na = math.sqrt(sum(x*x for x in a)); nb = math.sqrt(sum(y*y for y in b))
    return d/(na*nb+1e-9)

def main():
    if len(sys.argv) < 2:
        print('usage: ask.py "question"'); sys.exit(1)
    q = " ".join(sys.argv[1:])
    idx = json.load(open(IDX))
    recs = idx["records"]
    qv = embed(q)
    scored = sorted(recs, key=lambda r: cos(qv, r["vec"]), reverse=True)[:TOPK]
    # dedup by shortcode, keep order
    seen, ctx, cites = set(), [], []
    for r in scored:
        ctx.append(f"[{r['shortcode']}] {r['text']}")
        if r["shortcode"] not in seen:
            seen.add(r["shortcode"]); cites.append((r["shortcode"], r["url"], r.get("topic")))
    context = "\n\n".join(ctx)
    prompt = (
        f"You report what @{ACCOUNT} posts actually say. Ground every statement in the CONTEXT.\n"
        "RULES:\n"
        "1. Report ALL relevant details that appear in the CONTEXT, using its own examples, names, "
        "numbers and wording. Quote or closely paraphrase.\n"
        "2. NEVER invent anything absent from the CONTEXT. Do not make up names, numbers, awards, "
        "or examples, and do not fill gaps with outside/general knowledge.\n"
        "3. Give a partial answer when the CONTEXT covers part of the question. Answer the parts it covers, "
        "then add a short 'Not in the content:' line listing the asked parts that are missing.\n"
        "4. Only if the CONTEXT contains NOTHING relevant, reply exactly: "
        f"'The @{ACCOUNT} content doesn't cover this.'\n"
        "5. Cite the [shortcode] tags behind each point.\n\n"
        f"CONTEXT:\n{context}\n\nQUESTION: {q}\n\nANSWER (only from CONTEXT):")
    body = json.dumps({"model": GENMODEL, "prompt": prompt, "stream": False,
                       "options": {"temperature": 0.0, "top_p": 0.9}}).encode()
    req = urllib.request.Request(GEN, data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=180) as r:
        ans = json.loads(r.read())["response"].strip()
    print(ans)
    print("\n--- sources ---")
    for sc, url, topic in cites:
        print(f"[{sc}] {topic} -> {url}")

if __name__ == "__main__":
    main()
