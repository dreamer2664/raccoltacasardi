#!/usr/bin/env python3
"""Keep only strictly verified pieces in the main-building tree; move the rest to unverified."""
import csv, json, shutil
from pathlib import Path

ROOT = Path(__file__).parent.parent
KEEP = {
    "CAS-0021",  # facade, 2560x1440, 276 SIFT inliers vs user reference
    "CAS-0040",  # facade, alternate angle
    "CAS-0044",  # entrance, same portal and stone piers
    "CAS-0052", "CAS-0053",  # official POF, facade/entrance
    "CAS-0058", "CAS-0059",  # official POF, facade/entrance
    "CAS-0062", "CAS-0063",  # official POF, computer laboratory
    "CAS-0074",  # interior hall with window rhythm (official site)
}

csv_path = ROOT / "00_MASTER_INDEX" / "images.csv"
rows = list(csv.DictReader(csv_path.open(encoding="utf-8")))
moved = 0
for r in rows:
    if r["edificio"] != "01_SEDE_CENTRALE" or r["ID"] in KEEP:
        continue
    src = ROOT / r["file_locale"]
    dest_dir = ROOT / "07_NON_CLASSIFICATO" / "Contesto_Casardi_Verifica_Incorso"
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest = dest_dir / src.name
    if src.exists():
        shutil.move(str(src), str(dest))
    r["file_locale"] = str(dest.relative_to(ROOT))
    r["edificio"] = "07_NON_CLASSIFICATO"
    r["ambiente"] = "Contesto_Casardi_Verifica_Incorso"
    r["affidabilita"] = "MEDIA" if r["affidabilita"] == "ALTA" else r["affidabilita"]
    moved += 1

with csv_path.open("w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

main = [r for r in rows if r["edificio"] == "01_SEDE_CENTRALE"]
print("moved out of main:", moved)
print("main photos now:", len(main))
for r in main:
    print(r["ID"], r["affidabilita"], r["ambiente"], r["file_locale"])

md = ["# Database fotografico generale", "",
      f"Totale immagini acquisite e registrate: **{len(rows)}**.",
      "Sede centrale (verifica stretta): **%d** immagini." % len(main),
      "Le immagini in `07_NON_CLASSIFICATO` hanno contesto Casardi ma **non** sono dimostrate appartenere a Via d'Aragona.",
      "", "| ID | File | Edificio | Ambiente | Affidabilità | Risoluzione | Fonte |",
      "|---|---|---|---|---|---|---|"]
for r in rows:
    md.append(f"| {r['ID']} | {r['file_locale']} | {r['edificio']} | {r['ambiente']} | {r['affidabilita']} | {r['risoluzione']} | {r['piattaforma']} |")
(ROOT / "00_MASTER_INDEX" / "images.md").write_text("\n".join(md) + "\n", encoding="utf-8")
