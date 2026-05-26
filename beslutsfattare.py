"""
beslutsfattare.py – Slå upp beslutsfattare enligt KTH:s och SCI:s delegationsordningar.

Användning:
    python beslutsfattare.py

Kräver:
    claude CLI installerat och inloggat (Claude Code).
    Textfiler i data/ (genereras av extract_pdfs.py).
"""
import subprocess
from pathlib import Path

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


def query_beslutsfattare(documents_text: str, question: str) -> str:
    """Anropar claude -p med dokumenten och frågan via stdin. Returnerar svaret."""
    stdin_text = f"{SYSTEM_PROMPT}\n\n{documents_text}\n\nFRÅGA: {question}"
    result = subprocess.run(
        ["claude", "-p", "--dangerously-skip-permissions"],
        input=stdin_text,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return f"Fel vid anrop till Claude: {result.stderr.strip() or 'okänt fel'}"
    return result.stdout.strip()


def main():
    print("📋 Läser delegationsordningar ...", end=" ", flush=True)
    try:
        documents_text = load_documents(DATA_DIR)
    except FileNotFoundError as e:
        print(f"\n❌ {e}")
        raise SystemExit(1)
    print("✓\n")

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
        answer = query_beslutsfattare(documents_text, question)
        print(answer)
        print()


if __name__ == "__main__":
    main()
