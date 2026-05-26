import pytest
from unittest.mock import patch, MagicMock
import summarize_docs


def test_no_txt_files_exits(tmp_path):
    """main() exits with SystemExit(1) when no .txt files exist in DATA_DIR."""
    with patch("summarize_docs.DATA_DIR", tmp_path):
        with pytest.raises(SystemExit) as exc_info:
            summarize_docs.main()
    assert exc_info.value.code == 1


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
