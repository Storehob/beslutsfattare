"""Tester för beslutsfattare.py"""
from unittest.mock import MagicMock, patch
from pathlib import Path
import pytest


def test_load_documents_returns_combined_text(tmp_path):
    """load_documents ska läsa alla .txt-filer och returnera deras sammanfogade innehåll."""
    from beslutsfattare import load_documents

    # Skapa testfiler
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


def test_query_beslutsfattare_calls_claude(mock_client):
    """query_beslutsfattare ska anropa Claude och returnera svarstexten."""
    from beslutsfattare import query_beslutsfattare

    mock_response = MagicMock()
    mock_response.content = [MagicMock(text="👤 Beslutsfattare: Prefekt")]
    mock_client.messages.create.return_value = mock_response

    result = query_beslutsfattare(mock_client, "Dokument text här", "Vem anställer postdoktor?")

    assert "Prefekt" in result
    mock_client.messages.create.assert_called_once()


def test_query_beslutsfattare_uses_correct_model(mock_client):
    """query_beslutsfattare ska använda claude-haiku-4-5-20251001."""
    from beslutsfattare import query_beslutsfattare, MODEL

    mock_response = MagicMock()
    mock_response.content = [MagicMock(text="Svar")]
    mock_client.messages.create.return_value = mock_response

    query_beslutsfattare(mock_client, "Dokument", "Fråga?")

    call_kwargs = mock_client.messages.create.call_args.kwargs
    assert call_kwargs["model"] == MODEL


def test_query_beslutsfattare_uses_cache_control(mock_client):
    """query_beslutsfattare ska använda cache_control på dokumenttexten."""
    from beslutsfattare import query_beslutsfattare

    mock_response = MagicMock()
    mock_response.content = [MagicMock(text="Svar")]
    mock_client.messages.create.return_value = mock_response

    query_beslutsfattare(mock_client, "Dokument", "Fråga?")

    call_kwargs = mock_client.messages.create.call_args.kwargs
    system_blocks = call_kwargs["system"]
    # Kontrollera att minst ett block har cache_control
    has_cache = any(
        block.get("cache_control") == {"type": "ephemeral"}
        for block in system_blocks
        if isinstance(block, dict)
    )
    assert has_cache, "Dokumenttexten ska ha cache_control ephemeral"


def test_query_beslutsfattare_passes_question_as_user_message(mock_client):
    """query_beslutsfattare ska skicka frågan som user-meddelande."""
    from beslutsfattare import query_beslutsfattare

    mock_response = MagicMock()
    mock_response.content = [MagicMock(text="Svar")]
    mock_client.messages.create.return_value = mock_response

    query_beslutsfattare(mock_client, "Dokument", "Vem anställer postdoktor?")

    call_kwargs = mock_client.messages.create.call_args.kwargs
    messages = call_kwargs["messages"]
    assert messages[0]["content"] == "Vem anställer postdoktor?"


@pytest.fixture
def mock_client():
    return MagicMock()
