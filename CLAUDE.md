# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

**Beslutsfattare** is a Swedish CLI tool for looking up decision-makers in KTH and SCI-skolan governance documents (delegation orders). Users type a question in Swedish (e.g. "Vem beslutar om att anställa en postdoc?") and the tool returns the decision-maker, delegation status, and source citation.

## Commands

### First-time setup
```bash
pip install -r requirements.txt   # Install pdfminer.six and pytest
# Place the four source PDFs in the project root (see .gitignore for filenames)
python extract_pdfs.py            # Extract PDFs → data/*.txt  (one-time)
python summarize_docs.py          # Summarize raw text → compact decision blocks (one-time)
```

Re-run `summarize_docs.py` if the source PDFs are updated.

### Run the interactive CLI
```bash
python beslutsfattare.py
```
Type `avsluta` (or `exit`/`quit`) to stop. The tool reads all `data/*.txt` files on startup, then prompts for questions in a loop.

### Run tests
```bash
pytest tests/ -v                          # all tests
pytest tests/test_beslutsfattare.py -v    # single file
pytest tests/test_beslutsfattare.py::test_load_documents -v  # single test
```

## Architecture

Two-stage design:

1. **Extraction (one-time):** `extract_pdfs.py` uses `pdfminer.six` to convert four governance PDFs into plain-text files under `data/` (gitignored).

2. **Query (interactive):** `beslutsfattare.py` loads all `data/*.txt` files into memory at startup, then for each user question calls the `claude` CLI via `subprocess`. The entire document corpus plus the system prompt is passed via stdin on every query — no in-process Claude SDK or API key is used.

### Key design decisions

- **`claude -p --dangerously-skip-permissions` via subprocess** — avoids the need for an `ANTHROPIC_API_KEY`; authentication is handled by the locally installed Claude Code CLI.
- **Documents embedded in stdin** — the full text of all four governance documents is sent to Claude on every query. This is simple and correct, though not token-efficient for long sessions.
- **Structured Swedish output format** — `SYSTEM_PROMPT` in `beslutsfattare.py` enforces a fixed block format (👤 Beslutsfattare / 🔁 Vidaredelegering / 📄 Källa / 💬 Motivering). Do not break this format.

### Source documents (not in git)
| Text file | Source PDF |
|-----------|-----------|
| `data/delegationsordning-kth.txt` | KTH delegation order |
| `data/sci-arbets-delegationsordning.txt` | SCI-skolan work & delegation order |
| `data/arbetsordning-kth.txt` | KTH work order |
| `data/verksamhetsstodet.txt` | Verksamhetsstödet work & delegation order |

## Testing approach

Tests mock `subprocess.run` to avoid requiring a live `claude` CLI. When adding new behavior to `query_beslutsfattare()`, patch at `beslutsfattare.subprocess.run`. When testing `load_documents()`, use `tmp_path` fixtures with real `.txt` files.
