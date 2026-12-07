"""Render the deck to PNGs (deck/render/slide-N.png) so every slide can be checked by eye.

PowerPoint file -> PDF with LibreOffice (headless) -> PNG per page with PyMuPDF.
"""
import subprocess
import sys
import tempfile
from pathlib import Path

import pymupdf

sys.path.insert(0, str(Path(__file__).resolve().parent))
from recalc_excel import soffice  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DECK = ROOT / "deck" / "UPI_City_Expansion.pptx"
OUT = ROOT / "deck" / "render"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as prof:
        subprocess.run([soffice(), "--headless", f"-env:UserInstallation={Path(prof).as_uri()}",
                        "--convert-to", "pdf", "--outdir", str(OUT), str(DECK)],
                       check=True, capture_output=True, timeout=300)
    pdf = OUT / (DECK.stem + ".pdf")
    doc = pymupdf.open(pdf)
    for i, page in enumerate(doc, start=1):
        page.get_pixmap(dpi=110).save(OUT / f"slide-{i}.png")
    print(f"{len(doc)} slides rendered to {OUT}")


if __name__ == "__main__":
    main()
