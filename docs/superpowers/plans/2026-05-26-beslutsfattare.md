# Beslutsfattare CLI – Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bygg ett interaktivt CLI-verktyg som låter användaren skriva en fråga på svenska och få besked om vem som fattar beslutet enligt KTH:s och SCI:s delegationsordningar.

**Architecture:** Alla fyra PDF-dokument extraheras en gång till textfiler. Vid körning läses texterna in i minnet och skickas till Claude API (claude-haiku-4-5) med prompt caching, tillsammans med användarens fråga. Svaret formateras och skrivs ut i terminalen.

**Tech Stack:** Python 3, `anthropic` SDK (prompt caching), `pdfminer.six`, `python-dotenv`, `pytest`

---

## Task 1: Projektstruktur och beroenden

**Files:**
- Create: `requirements.txt`
- Create: `.env.example`
- Modify: `.gitignore`

- [ ] **Steg 1: Skapa requirements.txt**

```
anthropic>=0.40.0
pdfminer.six>=20221105
python-dotenv>=1.0.0
pytest>=8.0.0
```

- [ ] **Steg 2: Skapa .env.example**

```
ANTHROPIC_API_KEY=sk-ant-...
```

- [ ] **Steg 3: Skapa .gitignore**

```
.env
data/
__pycache__/
.pytest_cache/
*.pyc
```

- [ ] **Steg 4: Installera beroenden**

```bash
pip install -r requirements.txt
```

Förväntat: Alla paket installeras utan fel. `anthropic` och `pdfminer.six` är redan installerade sedan tidigare.

- [ ] **Steg 5: Committa**

```bash
git add requirements.txt .env.example .gitignore
git commit -m "chore: project setup – requirements and gitignore"
```

---

## Task 2: PDF-extraktionsskript

**Files:**
- Create: `extract_pdfs.py`
- Create: `data/` (katalog skapas av skriptet)

- [ ] **Steg 1: Skapa extract_pdfs.py**

```python
"""
Engångsskript: extraherar text från PDF-källorna till data/*.txt.
Kör: python extract_pdfs.py
"""
from pathlib import Path
from pdfminer.high_level import extract_text

PDFS = {
    "delegationsordning-kth.txt": "Delegationsordning-for-KTH.pdf",
    "sci-arbets-delegationsordning.txt": "Arbets- och delegationsordning för SCI-skolan.pdf",
    "verksamhetsstodet.txt": "Arbets-och-delegationsordning-for-verksamhetsstodet.pdf",
    "arbetsordning-kth.txt": "Arbetsordning-vid-KTH-publicerad.pdf",
}

def main():
    data_dir = Path("data")
    data_dir.mkdir(exist_ok=True)

    for output_name, pdf_name in PDFS.items():
        pdf_path = Path(pdf_name)
        if not pdf_path.exists():
            print(f"⚠️  Hittade inte: {pdf_name} – hoppar över")
            continue
        print(f"Extraherar {pdf_name} ...", end=" ", flush=True)
        text = extract_text(str(pdf_path))
        output_path = data_dir / output_name
        output_path.write_text(text, encoding="utf-8")
        print(f"✓ ({len(text):,} tecken → {output_path})")

    print("\nKlart! Alla filer sparade i data/")

if __name__ == "__main__":
    main()
```

- [ ] **Steg 2: Kör extraktionsskriptet**

```bash
python extract_pdfs.py
```

Förväntat utdata:
```
Extraherar Delegationsordning-for-KTH.pdf ... ✓ (92,380 tecken → data/delegationsordning-kth.txt)
Extraherar Arbets- och delegationsordning för SCI-skolan.pdf ... ✓ (33,150 tecken → data/sci-arbets-delegationsordning.txt)
Extraherar Arbets-och-delegationsordning-for-verksamhetsstodet.pdf ... ✓ (57,038 tecken → data/verksamhetsstodet.txt)
Extraherar Arbetsordning-vid-KTH-publicerad.pdf ... ✓ (74,548 tecken → data/arbetsordning-kth.txt)

Klart! Alla filer sparade i data/
```

- [ ] **Steg 3: Committa**

```bash
git add extract_pdfs.py
git commit -m "feat: add PDF extraction script"
```

(Notera: `data/` ligger i `.gitignore` – textfilerna committas inte.)

---

## Task 3: Kärn-API-funktion (TDD)

**Files:**
- Create: `tests/test_beslutsfattare.py`
- Create: `beslutsfattare.py` (initial version med bara kärnfunktionen)

- [ ] **Steg 1: Skapa tests-katalog och skriv det misslyckande testet**

```bash
mkdir -p tests
touch tests/__init__.py
```

Skapa `tests/test_beslutsfattare.py`:

```python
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
    from beslutsfattare import query_beslutsfattare

    mock_response = MagicMock()
    mock_response.content = [MagicMock(text="Svar")]
    mock_client.messages.create.return_value = mock_response

    query_beslutsfattare(mock_client, "Dokument", "Fråga?")

    call_kwargs = mock_client.messages.create.call_args.kwargs
    assert call_kwargs["model"] == "claude-haiku-4-5-20251001"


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


@pytest.fixture
def mock_client():
    return MagicMock()
```

- [ ] **Steg 2: Kör testerna – verifiera att de misslyckas**

```bash
pytest tests/test_beslutsfattare.py -v
```

Förväntat: Alla tester misslyckas med `ModuleNotFoundError` eller `ImportError` (beslutsfattare.py finns inte än).

- [ ] **Steg 3: Skapa beslutsfattare.py med kärnfunktionerna**

```python
"""
beslutsfattare.py – Slå upp beslutsfattare enligt KTH:s och SCI:s delegationsordningar.

Användning:
    python beslutsfattare.py

Kräver:
    ANTHROPIC_API_KEY i .env eller miljövariabel.
    Textfiler i data/ (genereras av extract_pdfs.py).
"""
from pathlib import Path
from dotenv import load_dotenv
import anthropic
import os

MODEL = "claude-haiku-4-5-20251001"
DATA_DIR = Path(__file__).parent / "data"

SYSTEM_PROMPT = """Du är expert på KTH:s och SCI:s delegationsordningar.
Din uppgift är att identifiera vem som beslutar om ett givet ärende.

Svara ALLTID i exakt detta format:
─────────────────────────────────────────────────
👤 Beslutsfattare:   [roll/titel]
🔁 Vidaredelegering: [Ja / Nej / Ja upp till X kr / Ej angivet]
📄 Källa:            [dokumentnamn, avsnitt]
💬 Motivering:       [kort citat eller förklaring]
─────────────────────────────────────────────────

Om beslutet berörs av flera nivåer, upprepa blocket för varje beslutsfattare.
Om frågan faller utanför dokumentens scope, svara:
"Kan inte besvara – frågan täcks inte av dessa dokument."
Svara alltid på svenska."""


def load_documents(data_dir: Path) -> str:
    """Läser alla .txt-filer i data_dir och returnerar dem sammanfogade med filnamnsrubriker."""
    txt_files = sorted(data_dir.glob("*.txt"))
    if not txt_files:
        raise FileNotFoundError(f"Inga .txt-filer hittades i {data_dir}. Kör extract_pdfs.py först.")
    
    parts = []
    for path in txt_files:
        text = path.read_text(encoding="utf-8")
        parts.append(f"=== {path.name} ===\n{text}")
    
    return "\n\n".join(parts)


def query_beslutsfattare(client: anthropic.Anthropic, documents_text: str, question: str) -> str:
    """Skickar frågan till Claude med dokumenten som cachad kontext. Returnerar svaret."""
    response = client.messages.create(
        model=MODEL,
        max_tokens=1024,
        system=[
            {
                "type": "text",
                "text": SYSTEM_PROMPT,
            },
            {
                "type": "text",
                "text": documents_text,
                "cache_control": {"type": "ephemeral"},
            },
        ],
        messages=[{"role": "user", "content": question}],
    )
    return response.content[0].text


def main():
    load_dotenv()
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        print("❌ Saknar ANTHROPIC_API_KEY. Skapa en .env-fil med din nyckel.")
        print("   Se .env.example för format.")
        raise SystemExit(1)

    print("📋 Läser delegationsordningar ...", end=" ", flush=True)
    try:
        documents_text = load_documents(DATA_DIR)
    except FileNotFoundError as e:
        print(f"\n❌ {e}")
        raise SystemExit(1)
    print("✓\n")

    client = anthropic.Anthropic(api_key=api_key)

    print("📋 Beslutsfattare – KTH/SCI delegationsordning")
    print("   Skriv din fråga. 'avsluta' för att stänga.\n")

    while True:
        try:
            question = input("❓ Fråga: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nAvslutar.")
            break

        if not question:
            continue
        if question.lower() in ("avsluta", "exit", "quit"):
            print("Hejdå!")
            break

        print()
        answer = query_beslutsfattare(client, documents_text, question)
        print(answer)
        print()


if __name__ == "__main__":
    main()
```

- [ ] **Steg 4: Kör testerna – verifiera att de passerar**

```bash
pytest tests/test_beslutsfattare.py -v
```

Förväntat:
```
tests/test_beslutsfattare.py::test_load_documents_returns_combined_text PASSED
tests/test_beslutsfattare.py::test_load_documents_includes_filenames PASSED
tests/test_beslutsfattare.py::test_load_documents_raises_if_no_files PASSED
tests/test_beslutsfattare.py::test_query_beslutsfattare_calls_claude PASSED
tests/test_beslutsfattare.py::test_query_beslutsfattare_uses_correct_model PASSED
tests/test_beslutsfattare.py::test_query_beslutsfattare_uses_cache_control PASSED

6 passed in ...s
```

- [ ] **Steg 5: Committa**

```bash
git add beslutsfattare.py tests/
git commit -m "feat: add core query function and tests"
```

---

## Task 4: Rök-test mot riktigt API

**Files:**
- Modify: `.env` (skapa från .env.example med riktig nyckel)

- [ ] **Steg 1: Skapa .env med din API-nyckel**

Gå till [console.anthropic.com](https://console.anthropic.com) och skapa en API-nyckel. Skapa sedan `.env`:

```
ANTHROPIC_API_KEY=sk-ant-<din-nyckel>
```

- [ ] **Steg 2: Kör ett rök-test mot riktigt API**

```bash
python -c "
from dotenv import load_dotenv
from pathlib import Path
import anthropic, os
from beslutsfattare import load_documents, query_beslutsfattare

load_dotenv()
client = anthropic.Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
docs = load_documents(Path('data'))
svar = query_beslutsfattare(client, docs, 'Vem beslutar om anställning av postdoktor vid SCI?')
print(svar)
"
```

Förväntat: Strukturerat svar med `👤 Beslutsfattare`, `🔁 Vidaredelegering`, `📄 Källa`, `💬 Motivering`. Ska nämna **Prefekt** och hänvisa till SCI:s arbets- och delegationsordning avsnitt 3.2.2.

- [ ] **Steg 3: Verifiera att andra anropet går snabbare (prompt cache-träff)**

```bash
python -c "
from dotenv import load_dotenv
from pathlib import Path
import anthropic, os, time
from beslutsfattare import load_documents, query_beslutsfattare

load_dotenv()
client = anthropic.Anthropic(api_key=os.getenv('ANTHROPIC_API_KEY'))
docs = load_documents(Path('data'))

t1 = time.time()
query_beslutsfattare(client, docs, 'Vem beslutar om budget för SCI-skolan?')
print(f'Första anrop: {time.time()-t1:.1f}s')

t2 = time.time()
query_beslutsfattare(client, docs, 'Vem beslutar om docentbefordran?')
print(f'Andra anrop: {time.time()-t2:.1f}s  (bör vara snabbare – cache-träff)')
"
```

Förväntat: Andra anropet är märkbart snabbare (cache-träff på dokumenttexten).

- [ ] **Steg 4: Committa**

```bash
git add .env.example  # om den inte redan är committad
git commit -m "feat: smoke test passes – API integration verified"
```

---

## Task 5: Kör hela CLI:t och avsluta med en sista commit

- [ ] **Steg 1: Kör det interaktiva CLI:t**

```bash
python beslutsfattare.py
```

Testa följande frågor och verifiera rimliga svar:

1. `Vem beslutar om anställning av postdoktor?` → Prefekt (SCI 3.2.2)
2. `Vem beslutar om universitetets budget?` → Rektor / Universitetsdirektör beroende på nivå
3. `Vem beslutar om docentbefordran?` → Fakultetsnämnden
4. `Avsluta` → programmet avslutas

- [ ] **Steg 2: Kör hela testsviten en sista gång**

```bash
pytest tests/ -v
```

Förväntat: 6 passed, 0 failed.

- [ ] **Steg 3: Slutcommit**

```bash
git add -A
git commit -m "feat: beslutsfattare CLI complete and tested"
```

---

## Snabbreferens

```bash
# Första gången (extrahera PDF:er):
python extract_pdfs.py

# Varje gång du vill slå upp en beslutsfattare:
python beslutsfattare.py

# Kör tester:
pytest tests/ -v
```
