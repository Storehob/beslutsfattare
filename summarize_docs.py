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


if __name__ == "__main__":
    main()
