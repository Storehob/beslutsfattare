"""
summarize_docs.py – Sammanfattar råtexter till kompakta beslutsstrukturer.

Användning:
    python summarize_docs.py

Kräver:
    data/*.txt (genereras av extract_pdfs.py)
    claude CLI installerat och inloggat (Claude Code).
"""
import subprocess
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


def write_atomic(path: Path, content: str) -> None:
    """Skriver content till path atomärt via en temporär fil."""
    tmp = path.with_suffix(".tmp")
    tmp.write_text(content, encoding="utf-8")
    tmp.rename(path)


def main():
    txt_files = sorted(DATA_DIR.glob("*.txt"))
    if not txt_files:
        print(f"❌ Inga .txt-filer hittades i {DATA_DIR}. Kör extract_pdfs.py först.")
        raise SystemExit(1)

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
