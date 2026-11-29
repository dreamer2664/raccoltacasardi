#!/usr/bin/env python3
"""Regenerate 00_MASTER_INDEX/images.md strictly from the authoritative images.csv."""
from pathlib import Path
import csv

ROOT = Path(__file__).resolve().parents[1]
with (ROOT / "00_MASTER_INDEX" / "images.csv").open(newline="", encoding="utf-8") as f:
    rows = list(csv.DictReader(f))
main = [r for r in rows if r["edificio"] == "01_SEDE_CENTRALE"]
md = ["# Database fotografico generale", "",
      f"Totale immagini acquisite e registrate: **{len(rows)}**.",
      f"Sede centrale (verifica stretta): **{len(main)}** immagini.",
      "Le immagini in `07_NON_CLASSIFICATO` hanno contesto Casardi ma **non** sono dimostrate appartenere a Via d'Aragona.",
      "",
      "| ID | File | Edificio | Ambiente | Affidabilità | Risoluzione | Fonte |",
      "|---|---|---|---|---|---|---|"]
for r in rows:
    md.append("| {ID} | {file_locale} | {edificio} | {ambiente} | {affidabilita} | {risoluzione} | {piattaforma} |".format(**r))
(ROOT / "00_MASTER_INDEX" / "images.md").write_text("\n".join(md) + "\n", encoding="utf-8")
print(f"wrote images.md from {len(rows)} CSV rows ({len(main)} main, {len(rows) - len(main)} unclassified)")
