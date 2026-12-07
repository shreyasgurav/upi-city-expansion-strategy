"""Recalculate the Excel model with LibreOffice (headless) and report any formula errors.

openpyxl writes formulas without results. This script:
  1. copies model/UPI_City_Expansion_Model.xlsx to model/recalculated/ (git-ignored)
  2. opens the copy in LibreOffice with no window, runs calculateAll() and saves it
  3. reads the copy back with openpyxl (data_only=True) and lists any #REF!, #NAME?, #DIV/0! ...

tests/test_model_values.py reads the recalculated copy. The shipped model keeps clean formulas and
is flagged so Excel recalculates everything when it opens.

Usage: python scripts/recalc_excel.py [--keep-values]
  --keep-values  also copy the recalculated file over the shipped model, so viewers that do not
                 calculate (previews, pandas) see numbers. Formulas stay formulas either way.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "model" / "UPI_City_Expansion_Model.xlsx"
OUTDIR = ROOT / "model" / "recalculated"
ERRORS = ("#REF!", "#NAME?", "#DIV/0!", "#VALUE!", "#N/A", "#NUM!", "#NULL!", "Err:")

MACRO = """<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE script:module PUBLIC "-//OpenOffice.org//DTD OfficeDocument 1.0//EN" "module.dtd">
<script:module xmlns:script="http://openoffice.org/2000/script" script:name="Module1" script:language="StarBasic">
Sub RecalculateAndSave()
  ThisComponent.calculateAll()
  ThisComponent.store()
  ThisComponent.close(True)
End Sub
</script:module>"""


def soffice() -> str:
    for c in [shutil.which("soffice"), "/Applications/LibreOffice.app/Contents/MacOS/soffice", "/usr/bin/soffice"]:
        if c and Path(c).exists():
            return c
    sys.exit("LibreOffice (soffice) not found. Install it: brew install --cask libreoffice")


def recalc(path: Path) -> Path:
    OUTDIR.mkdir(parents=True, exist_ok=True)
    out = OUTDIR / path.name
    shutil.copy(path, out)
    exe = soffice()
    with tempfile.TemporaryDirectory() as prof:
        url = Path(prof).as_uri()
        subprocess.run([exe, "--headless", "--terminate_after_init", f"-env:UserInstallation={url}"],
                       capture_output=True, timeout=120)
        mdir = Path(prof) / "user" / "basic" / "Standard"
        mdir.mkdir(parents=True, exist_ok=True)
        (mdir / "Module1.xba").write_text(MACRO)
        r = subprocess.run([exe, "--headless", "--norestore", f"-env:UserInstallation={url}",
                            "macro:///Standard.Module1.RecalculateAndSave", str(out)],
                           capture_output=True, text=True, timeout=300)
        if r.returncode != 0:
            sys.exit(f"LibreOffice failed: {r.stderr[:500]}")
    return out


def scan(path: Path) -> dict:
    wb_f = openpyxl.load_workbook(path)
    wb_v = openpyxl.load_workbook(path, data_only=True)
    n_formulas, errors, empty = 0, {}, []
    for ws in wb_f.worksheets:
        wv = wb_v[ws.title]
        for row in ws.iter_rows():
            for c in row:
                if isinstance(c.value, str) and c.value.startswith("="):
                    n_formulas += 1
                    v = wv[c.coordinate].value
                    if v is None:
                        empty.append(f"{ws.title}!{c.coordinate}")
                    elif isinstance(v, str) and v.startswith(ERRORS):
                        errors.setdefault(v, []).append(f"{ws.title}!{c.coordinate}")
    return {"file": str(path.relative_to(ROOT)), "total_formulas": n_formulas,
            "total_errors": sum(len(v) for v in errors.values()), "errors": {k: v[:20] for k, v in errors.items()},
            "formulas_without_value": len(empty), "examples_without_value": empty[:10]}


def main():
    out = recalc(MODEL)
    report = scan(out)
    print(json.dumps(report, indent=2))
    if "--keep-values" in sys.argv and report["total_errors"] == 0:
        shutil.copy(out, MODEL)
        print("copied recalculated values into the shipped model")
    sys.exit(1 if report["total_errors"] else 0)


if __name__ == "__main__":
    main()
