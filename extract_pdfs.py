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
