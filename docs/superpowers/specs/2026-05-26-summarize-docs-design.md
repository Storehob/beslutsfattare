# Design: One-Time Document Summarization for Token Efficiency

**Date:** 2026-05-26  
**Status:** Approved  

## Goal

Reduce tokens sent per query by replacing raw extracted document text with compact, structured summaries. After a one-time summarization step, every session sends significantly fewer tokens to Claude — without changing `beslutsfattare.py` or requiring an API key.

## Context

The current `data/*.txt` files are raw PDF extractions (~262 KB total). On every query, the full corpus is sent via stdin to `claude -p`. Governance documents contain significant noise: page headers, footers, page numbers, prose introductions, and repeated boilerplate. The information Claude actually needs is structured: who decides what, under what conditions, with what delegation, from which section.

## Architecture

### Setup flow

```
python extract_pdfs.py     # existing: PDFs → raw text in data/
python summarize_docs.py   # new, one-time: raw text → compact summaries in data/
python beslutsfattare.py   # unchanged: queries against data/*.txt
```

`bestutsfattare.py` requires zero changes — it reads whatever is in `data/*.txt`.

### `summarize_docs.py`

For each `.txt` file in `data/`:

1. Read the raw text.
2. Call `claude -p --dangerously-skip-permissions` via subprocess, passing a summarization prompt + document text via stdin.
3. Write the summary back to the same `.txt` file atomically (write to `<file>.tmp`, then `rename()`).

**Summarization prompt** instructs Claude to:
- Extract every decision entry as a structured block.
- Preserve: the decision matter, decision-maker role/title, delegation conditions, and source section reference.
- Discard: prose paragraphs, page numbers, headers, footers, repeated boilerplate.
- Output one block per decision in a consistent format, in Swedish.

### Output format per decision entry

```
BESLUT: [vad ärendet gäller]
BESLUTSFATTARE: [roll/titel]
VIDAREDELEGERING: [Ja / Nej / Ja upp till X kr / Ej angivet]
KÄLLA: [dokumentnamn, avsnitt]
```

This format is compact, unambiguous, and directly maps to the output format `beslutsfattare.py` already produces.

## Error Handling

| Condition | Behaviour |
|-----------|-----------|
| No `data/*.txt` files found | Print message: "Kör extract_pdfs.py först.", `SystemExit(1)` |
| `claude` subprocess fails on one file | Print warning with stderr, skip file, continue with remaining files |
| Partial write (subprocess crashes mid-output) | Atomic write via temp file + rename prevents corruption |

## Testing

- Mock `subprocess.run` at `summarize_docs.subprocess.run` to return a fake summary.
- Verify each `data/*.txt` is overwritten with subprocess stdout.
- Verify atomic write: temp file is created then renamed, not written directly.
- Test the no-files error path.
- Test that a subprocess failure on one file is skipped without aborting the run.

## CLAUDE.md Update

Add `python summarize_docs.py` to the first-time setup sequence, noting it runs after `extract_pdfs.py` and must be re-run if source PDFs change.
