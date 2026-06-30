# instagram-local-rag

**Turn any public Instagram account into a searchable, fully-local RAG knowledge base — zero cloud cost.**

> Built by **OMSHAKTHI (VIREON)**.


Point it at a content-heavy account (an educator, a consultancy, a niche how-to page), and it scrapes the posts, filters out the noise with a local LLM, pulls the *actual advice* out of videos (transcription) and carousel slides (OCR), then builds a semantic index you can ask questions against — with citations back to the source posts.

Everything runs on your own machine via [Ollama](https://ollama.com) + `faster-whisper`. No API keys, no per-token billing.

> **Built for a real use case:** the author used this to distil a study-abroad advice account into a grounded Q&A base for college applications. The taxonomy is swappable, so it works for any account.

---

## Why this exists

A lot of genuinely useful knowledge lives in Instagram carousels and reels — but it's unsearchable, buried in noise (promos, congrats posts, memes), and locked inside images and audio. This pipeline extracts it into text and makes it queryable, all locally.

## Pipeline

```
 1. scrape_instagrapi.py   captions + metadata      -> data/captions.jsonl
 2. classify2.py           local LLM keeps signal   -> data/classified2.jsonl
 3. download_media2.py     media for kept posts      -> data/media/<shortcode>/
 3b. transcribe.py         reels -> text (whisper)   -> <postdir>/transcript.txt
 3c. ocr_slides.py         slides -> text (vision)   -> <postdir>/ocr.txt
 4. build_rag.py           merge + chunk + embed     -> data/rag_index.json
 6. ask.py "question"      retrieve + grounded answer + citations
```

`group_report2.py` (optional) produces a human-readable Markdown index of everything classified.

## Local models

Install [Ollama](https://ollama.com), then:

```bash
ollama pull llama3.1          # classification + answering
ollama pull nomic-embed-text  # embeddings (768-dim)
ollama pull qwen2.5vl:7b      # slide OCR (vision)
```

`faster-whisper` handles transcription (defaults to CPU int8 — fast enough for short clips and works without a GPU).

## Setup

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
```

You authenticate to Instagram by **reusing your browser's existing login cookie** — no password is ever typed or stored. Log into instagram.com in Chrome first.

```bash
export IG_TARGET="the_account_handle"          # account to scrape (no @)
export IG_COOKIE_FILE="$HOME/.config/google-chrome/Default/Cookies"   # your profile
```

## Run it

```bash
python scripts/scrape_instagrapi.py      # 1. captions
python scripts/classify2.py              # 2. filter with local LLM
python scripts/download_media2.py        # 3. download kept posts' media
python scripts/transcribe.py             # 3b. transcribe videos
python scripts/ocr_slides.py             # 3c. OCR slides
python scripts/build_rag.py              # 4. build the index
python scripts/ask.py "your question"    # 6. ask away
```

## Adapting the taxonomy to your account

The classifier prompt is a plain text file. Copy the example, edit the categories to match what *you* want to keep, and point the pipeline at it:

```bash
cp prompts/classify.example.txt prompts/classify.mytopic.txt
# edit it...
export CLASSIFY_PROMPT="$PWD/prompts/classify.mytopic.txt"
export KEEP_CATEGORIES="keep"       # comma-separated; use * to keep everything
```

The pipeline indexes every post whose `category` is in `KEEP_CATEGORIES`. Any extra JSON fields your prompt emits (topic, flags) flow through to the report and index metadata.

## Configuration (env vars)

| Variable | Default | Purpose |
|---|---|---|
| `IG_TARGET` | *(required)* | Account handle to scrape |
| `IG_COOKIE_FILE` | Chrome default profile | Path to your browser's cookie store |
| `CLASSIFY_PROMPT` | `prompts/classify.example.txt` | Classification taxonomy prompt |
| `KEEP_CATEGORIES` | `keep` | Categories to download + index (`*` = all) |
| `OLLAMA_URL` | `http://localhost:11434` | Ollama endpoint |
| `CLASSIFY_MODEL` / `GEN_MODEL` | `llama3.1:latest` | Text LLM |
| `EMBED_MODEL` | `nomic-embed-text` | Embedding model |
| `OCR_MODEL` | `qwen2.5vl:7b` | Vision OCR model |
| `WHISPER_MODEL` / `WHISPER_DEVICE` / `WHISPER_COMPUTE` | `small.en` / `cpu` / `int8` | Transcription |
| `TOPK` | `8` | Chunks retrieved per query |

## Notes & gotchas (hard-won)

- **Auth via browser cookie is the reliable path.** instaloader's GraphQL enumeration and `yt-dlp` both tend to fail on fresh/burner accounts; instagrapi's mobile private API + a reused `sessionid` cookie is dependable for both captions and media.
- **Freshly-created scraping accounts get blocked** from enumerating posts for a while. Use an established, warmed-up login.
- **CUDA for faster-whisper** may be missing a matching cuBLAS build on very new GPUs (e.g. Blackwell). CPU int8 is the safe default and plenty fast for reels.
- **Local LLMs are decent at extraction, weaker at synthesis.** `ask.py` is deliberately strict: answer only from retrieved context, never invent, cite sources. For hard questions, treat the RAG as a *search engine over extracted text* and do the final reasoning yourself (or with a stronger model).
- Downloads are **paced and resumable** — re-run to mop up network failures.

## ⚖️ Legal & ethical use

- This tool is for **personal research and study** of **public** content.
- **The scraped data is not distributed with this repo** and must not be — `data/` is git-ignored. The posts belong to their creators; respect their copyright.
- Respect Instagram's Terms of Service and rate limits. Scrape gently and only what you're entitled to access.
- Never commit session/cookie files — they are live credentials. `.gitignore` already excludes them.

## Author

Designed and built by **OMSHAKTHI (VIREON)**. Born out of a real need — distilling a
study-abroad advice account into a grounded, citable Q&A base for college applications —
then generalized into a tool for any account. Stars and forks welcome.

## License

MIT — see [LICENSE](LICENSE).
