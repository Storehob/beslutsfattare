# Summarize Docs Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add a one-time `summarize_docs.py` script that replaces raw PDF-extracted text in `data/*.txt` with compact structured summaries, reducing tokens sent per query.

**Architecture:** A new standalone script mirrors the shape of `extract_pdfs.py` — reads `data/*.txt`, calls `claude -p --dangerously-skip-permissions` once per file via subprocess, and atomically overwrites each file with a structured summary. `beslutsfattare.py` is unchanged.

**Tech Stack:** Python stdlib (`subprocess`, `pathlib`, `sys`), `claude` CLI (already required), `pytest` + `unittest.mock`

---

### Task 1: Test and implement the "no txt files" error path

**Files:**
- Create: `tests/test_summarize_docs.py`
- Create: `summarize_docs.py`

- [ ] **Step 1: Create the test file with the first failing test**

Create `tests/test_summarize_docs.py`:

```python
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock
import summarize_docs


def test_no_txt_files_exits(tmp_path):
    """main() exits with SystemExit(1) when no .txt files exist in DATA_DIR."""
    with patch("summarize_docs.DATA_DIR", tmp_path):
        with pytest.raises(SystemExit) as exc_info:
            summarize_docs.main()
    assert exc_info.value.code == 1
```

- [ ] **Step 2: Run test to verify it fails**

```bash
pytest tests/test_summarize_docs.py::test_no_txt_files_exits -v
```

Expected: `ModuleNotFoundError: No module named 'summarize_docs'`

- [ ] **Step 3: Create minimal `summarize_docs.py`**

Create `summarize_docs.py`:

```python
"""
summarize_docs.py – Sammanfattar råtexter till kompakta beslutsstrukturer.

Användning:
    python summarize_docs.py

Kräver:
    data/*.txt (genereras av extract_pdfs.py)
    claude CLI installerat och inloggat (Claude Code).
"""
import subprocess
import sys
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"

SUMMARIZE_PROMPT = """Du är expert på svenska myndighetsdokument och delegationsordningar.
Din uppgift är att sammanfatta ett styrdokument som ett strukturerat register över beslutsposter.

För varje beslutspunkt i dokumentet, skriv ett block i exakt detta format:
BESLUT: [vad ärendet gäller, kortfattat]
BESLUTSFATTARE: [roll/titel]
VIDAREDELEGERING: [Ja / Nej / Ja upp till X kr / Ej angivet]
KÄLLA: [avsnitt eller paragraf]

Regler:
- Inkludera ALLA beslutsposter i dokumentet, utan undantag.
- Utelämna all löptext, sidnummer, sidhuvuden och sidfötter.
- Skriv på svenska.
- Separera varje block med en tom rad.
- Skriv ingenting utanför blocken."""


def main():
    txt_files = sorted(DATA_DIR.glob("*.txt"))
    if not txt_files:
        print(f"❌ Inga .txt-filer hittades i {DATA_DIR}. Kör extract_pdfs.py först.")
        sys.exit(1)
```

- [ ] **Step 4: Run test to verify it passes**

```bash
pytest tests/test_summarize_docs.py::test_no_txt_files_exits -v
```

Expected: `PASSED`

- [ ] **Step 5: Commit**

```bash
git add summarize_docs.py tests/test_summarize_docs.py
git commit -m "feat: add summarize_docs scaffold with no-files error path"
```

---

### Task 2: Test and implement `summarize_document()`

**Files:**
- Modify: `summarize_docs.py`
- Modify: `tests/test_summarize_docs.py`

- [ ] **Step 1: Add three failing tests**

Append to `tests/test_summarize_docs.py`:

```python
def test_summarize_document_returns_stdout(tmp_path):
    """summarize_document() returns stripped stdout from the claude subprocess."""
    doc = tmp_path / "delegationsordning-kth.txt"
    doc.write_text("raw content", encoding="utf-8")

    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = "  BESLUT: Anställning\nBESLUTSFATTARE: Rektor  \n"

    with patch("summarize_docs.subprocess.run", return_value=mock_result):
        result = summarize_docs.summarize_document(doc)

    assert result == "BESLUT: Anställning\nBESLUTSFATTARE: Rektor"


def test_summarize_document_passes_correct_args(tmp_path):
    """summarize_document() calls claude with the right CLI flags and stdin."""
    doc = tmp_path / "delegationsordning-kth.txt"
    doc.write_text("raw content", encoding="utf-8")

    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = "summary"

    with patch("summarize_docs.subprocess.run", return_value=mock_result) as mock_run:
        summarize_docs.summarize_document(doc)

    call_args = mock_run.call_args
    assert call_args[0][0] == ["claude", "-p", "--dangerously-skip-permissions"]
    stdin_text = call_args[1]["input"]
    assert summarize_docs.SUMMARIZE_PROMPT in stdin_text
    assert "delegationsordning-kth.txt" in stdin_text
    assert "raw content" in stdin_text


def test_summarize_document_raises_on_failure(tmp_path):
    """summarize_document() raises RuntimeError when the subprocess returns non-zero."""
    doc = tmp_path / "test.txt"
    doc.write_text("raw content", encoding="utf-8")

    mock_result = MagicMock()
    mock_result.returncode = 1
    mock_result.stderr = "claude: command not found"

    with patch("summarize_docs.subprocess.run", return_value=mock_result):
        with pytest.raises(RuntimeError, match="claude: command not found"):
            summarize_docs.summarize_document(doc)
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_summarize_docs.py -k "summarize_document" -v
```

Expected: `AttributeError: module 'summarize_docs' has no attribute 'summarize_document'`

- [ ] **Step 3: Implement `summarize_document()`**

Add to `summarize_docs.py` (after `SUMMARIZE_PROMPT`):

```python
def summarize_document(path: Path) -> str:
    """Anropar claude -p för att sammanfatta ett dokument. Returnerar sammanfattningen."""
    raw_text = path.read_text(encoding="utf-8")
    stdin_text = f"{SUMMARIZE_PROMPT}\n\n=== {path.name} ===\n{raw_text}"
    result = subprocess.run(
        ["claude", "-p", "--dangerously-skip-permissions"],
        input=stdin_text,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or "okänt fel")
    return result.stdout.strip()
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_summarize_docs.py -k "summarize_document" -v
```

Expected: all 3 `PASSED`

- [ ] **Step 5: Commit**

```bash
git add summarize_docs.py tests/test_summarize_docs.py
git commit -m "feat: implement summarize_document with subprocess call"
```

---

### Task 3: Test and implement `write_atomic()`

**Files:**
- Modify: `summarize_docs.py`
- Modify: `tests/test_summarize_docs.py`

- [ ] **Step 1: Add two failing tests**

Append to `tests/test_summarize_docs.py`:

```python
def test_write_atomic_writes_correct_content(tmp_path):
    """write_atomic() writes the given content to the target path."""
    target = tmp_path / "output.txt"
    summarize_docs.write_atomic(target, "BESLUT: Test\nBESLUTSFATTARE: Rektor")
    assert target.read_text(encoding="utf-8") == "BESLUT: Test\nBESLUTSFATTARE: Rektor"


def test_write_atomic_leaves_no_tmp_file(tmp_path):
    """write_atomic() leaves no .tmp file after a successful write."""
    target = tmp_path / "output.txt"
    summarize_docs.write_atomic(target, "content")
    assert not (tmp_path / "output.tmp").exists()
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_summarize_docs.py -k "write_atomic" -v
```

Expected: `AttributeError: module 'summarize_docs' has no attribute 'write_atomic'`

- [ ] **Step 3: Implement `write_atomic()`**

Add to `summarize_docs.py` (after `summarize_document`):

```python
def write_atomic(path: Path, content: str) -> None:
    """Skriver content till path atomärt via en temporär fil."""
    tmp = path.with_suffix(".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.rename(path)
```

- [ ] **Step 4: Run tests to verify they pass**

```bash
pytest tests/test_summarize_docs.py -k "write_atomic" -v
```

Expected: both `PASSED`

- [ ] **Step 5: Commit**

```bash
git add summarize_docs.py tests/test_summarize_docs.py
git commit -m "feat: implement write_atomic for safe file replacement"
```

---

### Task 4: Test and implement `main()` orchestration

**Files:**
- Modify: `summarize_docs.py`
- Modify: `tests/test_summarize_docs.py`

- [ ] **Step 1: Add two failing tests**

Append to `tests/test_summarize_docs.py`:

```python
def test_main_overwrites_txt_with_summary(tmp_path):
    """main() overwrites each .txt file with the claude-generated summary."""
    doc = tmp_path / "delegationsordning-kth.txt"
    doc.write_text("raw text", encoding="utf-8")

    mock_result = MagicMock()
    mock_result.returncode = 0
    mock_result.stdout = "BESLUT: Anställning\nBESLUTSFATTARE: Rektor"

    with patch("summarize_docs.DATA_DIR", tmp_path):
        with patch("summarize_docs.subprocess.run", return_value=mock_result):
            summarize_docs.main()

    assert doc.read_text(encoding="utf-8") == "BESLUT: Anställning\nBESLUTSFATTARE: Rektor"


def test_main_skips_failed_document_and_continues(tmp_path):
    """main() skips a document whose subprocess call fails without crashing."""
    doc1 = tmp_path / "aaa.txt"
    doc2 = tmp_path / "bbb.txt"
    doc1.write_text("content 1", encoding="utf-8")
    doc2.write_text("content 2", encoding="utf-8")

    fail_result = MagicMock()
    fail_result.returncode = 1
    fail_result.stderr = "connection error"

    success_result = MagicMock()
    success_result.returncode = 0
    success_result.stdout = "BESLUT: OK"

    with patch("summarize_docs.DATA_DIR", tmp_path):
        with patch("summarize_docs.subprocess.run", side_effect=[fail_result, success_result]):
            summarize_docs.main()  # must not raise

    assert doc1.read_text(encoding="utf-8") == "content 1"  # unchanged
    assert doc2.read_text(encoding="utf-8") == "BESLUT: OK"  # updated
```

- [ ] **Step 2: Run tests to verify they fail**

```bash
pytest tests/test_summarize_docs.py -k "test_main_overwrites or test_main_skips" -v
```

Expected: both `FAILED` — `main()` currently only handles the empty-directory case.

- [ ] **Step 3: Complete `main()` in `summarize_docs.py`**

Replace the existing `main()` with:

```python
def main():
    txt_files = sorted(DATA_DIR.glob("*.txt"))
    if not txt_files:
        print(f"❌ Inga .txt-filer hittades i {DATA_DIR}. Kör extract_pdfs.py först.")
        sys.exit(1)

    for path in txt_files:
        print(f"📄 Sammanfattar {path.name} ...", end=" ", flush=True)
        try:
            summary = summarize_document(path)
            write_atomic(path, summary)
            print("✓")
        except RuntimeError as e:
            print(f"\n⚠️  Misslyckades ({e}) – hoppar över.")

    print("\n✓ Klar. Starta beslutsfattare.py för att ställa frågor.")


if __name__ == "__main__":
    main()
```

- [ ] **Step 4: Run all tests**

```bash
pytest tests/test_summarize_docs.py -v
```

Expected: all 9 tests `PASSED`

- [ ] **Step 5: Run the full test suite to check for regressions**

```bash
pytest tests/ -v
```

Expected: all tests `PASSED`

- [ ] **Step 6: Commit**

```bash
git add summarize_docs.py tests/test_summarize_docs.py
git commit -m "feat: implement main() orchestration with skip-on-failure"
```

---

### Task 5: Update CLAUDE.md

**Files:**
- Modify: `CLAUDE.md`

- [ ] **Step 1: Update the first-time setup section**

In `CLAUDE.md`, replace:

```markdown
### First-time setup
```bash
pip install -r requirements.txt   # Install pdfminer.six and pytest
# Place the four source PDFs in the project root (see .gitignore for filenames)
python extract_pdfs.py            # Extract PDFs → data/*.txt  (one-time)
```
```

with:

```markdown
### First-time setup
```bash
pip install -r requirements.txt   # Install pdfminer.six and pytest
# Place the four source PDFs in the project root (see .gitignore for filenames)
python extract_pdfs.py            # Extract PDFs → data/*.txt  (one-time)
python summarize_docs.py          # Summarize raw text → compact decision blocks (one-time)
```

Re-run `summarize_docs.py` if the source PDFs are updated.
```
```

- [ ] **Step 2: Commit**

```bash
git add CLAUDE.md
git commit -m "docs: update CLAUDE.md with summarize_docs setup step"
```
