"""Tester för beslutsfattare.py"""
from unittest.mock import MagicMock, patch
from pathlib import Path
import pytest


# ── load_documents ─────────────────────────────────────────────────────────────

def test_load_documents_returns_combined_text(tmp_path):
    """load_documents ska läsa alla .txt-filer och returnera deras sammanfogade innehåll."""
    from beslutsfattare import load_documents

    (tmp_path / "doc1.txt").write_text("Innehåll ett", encoding="utf-8")
    (tmp_path / "doc2.txt").write_text("Innehåll två", encoding="utf-8")

    result = load_documents(tmp_path)

    assert "Innehåll ett" in result
    assert "Innehåll två" in result


def test_load_documents_includes_filenames(tmp_path):
    """load_documents ska inkludera filnamnet som rubrik för varje dokument."""
    from beslutsfattare import load_documents

    (tmp_path / "delegationsordning-kth.txt").write_text("Text här", encoding="utf-8")

    result = load_documents(tmp_path)

    assert "delegationsordning-kth.txt" in result


def test_load_documents_raises_if_no_files(tmp_path):
    """load_documents ska kasta ett fel om inga textfiler hittas."""
    from beslutsfattare import load_documents

    with pytest.raises(FileNotFoundError):
        load_documents(tmp_path)


# ── query_beslutsfattare ────────────────────────────────────────────────────────

def test_query_beslutsfattare_returns_claude_output():
    """query_beslutsfattare ska returnera stdout från claude -p."""
    with patch("beslutsfattare.subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(
            returncode=0, stdout="👤 Beslutsfattare: Prefekt\n", stderr=""
        )
        from beslutsfattare import query_beslutsfattare

        result = query_beslutsfattare("Dokument text här", "Vem anställer postdoktor?")

        assert "Prefekt" in result
        mock_run.assert_called_once()


def test_query_beslutsfattare_uses_claude_cli():
    """query_beslutsfattare ska anropa 'claude -p'."""
    with patch("beslutsfattare.subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0, stdout="Svar", stderr="")
        from beslutsfattare import query_beslutsfattare

        query_beslutsfattare("Dokument", "Fråga?")

        cmd = mock_run.call_args.args[0]
        assert cmd[0] == "claude"
        assert "-p" in cmd


def test_query_beslutsfattare_passes_documents_and_question_in_stdin():
    """query_beslutsfattare ska skicka dokumenttext och fråga via stdin."""
    with patch("beslutsfattare.subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(returncode=0, stdout="Svar", stderr="")
        from beslutsfattare import query_beslutsfattare

        query_beslutsfattare("Mina dokument", "Min fråga?")

        stdin_input = mock_run.call_args.kwargs["input"]
        assert "Mina dokument" in stdin_input
        assert "Min fråga?" in stdin_input


def test_query_beslutsfattare_returns_error_message_on_failure():
    """query_beslutsfattare ska returnera ett felmeddelande om claude returnerar felkod."""
    with patch("beslutsfattare.subprocess.run") as mock_run:
        mock_run.return_value = MagicMock(
            returncode=1, stdout="", stderr="claude: command not found"
        )
        from beslutsfattare import query_beslutsfattare

        result = query_beslutsfattare("Dokument", "Fråga?")

        assert "Fel" in result
