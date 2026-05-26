# Design: Prompt Caching via Anthropic SDK

**Date:** 2026-05-26  
**Status:** Approved  

## Goal

Reduce cost per session by replacing the `claude` CLI subprocess with the Anthropic Python SDK and enabling prompt caching on the static document corpus. After the first query, subsequent queries pay ~10% of the document input token cost.

## Context

The current implementation calls `claude -p --dangerously-skip-permissions` via `subprocess.run()`, passing the full system prompt + ~262 KB document corpus via stdin on every query. Prompt caching is impossible with this approach because each subprocess call is stateless. Switching to the SDK allows Anthropic to cache the system blocks server-side for 5 minutes.

## Architecture

### Startup sequence (unchanged shape, new API key check)

1. Load `ANTHROPIC_API_KEY` from `.env` via `python-dotenv`. If missing, print a clear error pointing to `.env.example` and exit.
2. Create a single `anthropic.Anthropic()` client instance.
3. Load `data/*.txt` documents into memory via `load_documents()`.
4. Enter the interactive query loop.

### `query_beslutsfattare(client, documents_text, question)` — new signature

Calls `client.messages.create()` with:

```python
system=[
    {
        "type": "text",
        "text": SYSTEM_PROMPT,
        "cache_control": {"type": "ephemeral"},
    },
    {
        "type": "text",
        "text": documents_text,
        "cache_control": {"type": "ephemeral"},
    },
],
messages=[{"role": "user", "content": question}],
model="claude-haiku-4-5-20251001",
max_tokens=1024,
```

Both system blocks carry `cache_control`, so the full prefix (prompt + documents) is cached after the first query. The user question is the only variable content.

### Model

`claude-haiku-4-5-20251001` — cheapest capable model, sufficient for structured lookup tasks.

## Dependencies

Add to `requirements.txt`:
```
anthropic>=0.40.0
python-dotenv>=1.0.0
```

Add to `.env` (from `.env.example`):
```
ANTHROPIC_API_KEY=sk-ant-...
```

## Error Handling

| Condition | Behaviour |
|-----------|-----------|
| `ANTHROPIC_API_KEY` missing at startup | Print Swedish error message pointing to `.env.example`, `SystemExit(1)` before loading documents |
| `anthropic.APIError` during query | Return Swedish error string, continue loop (same pattern as current subprocess error) |
| Missing `data/*.txt` | Unchanged — existing `FileNotFoundError` path |

## Testing

- Mock `anthropic.Anthropic` at `beslutsfattare.anthropic.Anthropic` to avoid live API calls.
- Verify `cache_control: {"type": "ephemeral"}` is present on both system content blocks.
- Verify `model` is `claude-haiku-4-5-20251001`.
- Test missing `ANTHROPIC_API_KEY` (patch `os.environ`).
- Existing `load_documents()` tests are unchanged.

## CLAUDE.md Update

Add a note that `ANTHROPIC_API_KEY` in `.env` is required, and that prompt caching means queries 2-N in a session are significantly cheaper than query 1.
