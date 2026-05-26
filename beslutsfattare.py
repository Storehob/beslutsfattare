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
    if not response.content:
        return "Inget svar mottaget från Claude."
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
