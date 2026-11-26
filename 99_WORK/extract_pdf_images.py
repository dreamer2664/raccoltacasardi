#!/usr/bin/env python3
"""Download selected public PDFs from the official site and extract embedded images."""
import hashlib, json, re, sys, time
from pathlib import Path
import requests, pymupdf

WORK = Path(__file__).parent
DL = WORK / "_downloads"
PDFDIR = WORK / "_pdfs"
PDFDIR.mkdir(exist_ok=True)
DL.mkdir(exist_ok=True)
media = json.loads((WORK / "wp_media.json").read_text(encoding="utf-8"))
s = requests.Session()
s.headers["User-Agent"] = "CasardiArchiveResearch/1.0"

INCLUDE = re.compile(r'brochure|ptof|\bpof\b|open.?day|presentaz|catalog|mostra|guida|relazione_ds|progetto|visita|planim|evacuaz|edific|storic|laboratorio|biblioteca|aula|concerto|jazz|annuario|fotograf|report', re.I)
EXCLUDE = re.compile(r'decreto|graduatoria|verbale|circolare|bando|avviso|determina|nomina|incarico|concorso|elezioni|piano_estate|pades|firmato|protocollo|grad|gara|contratt|fattura|liquidaz', re.I)

ids_file = Path(sys.argv[1]) if len(sys.argv) > 1 else None
if ids_file:
    wanted = {int(x) for x in ids_file.read_text().split() if x.strip().isdigit()}
    pdfs = [m for m in media if m["id"] in wanted]
else:
    pdfs = [m for m in media if m.get("mime_type") == "application/pdf"
            and INCLUDE.search(m["source_url"] + " " + m.get("slug", "") + " " + m.get("title", {}).get("rendered", ""))
            and not EXCLUDE.search(m["source_url"] + " " + m.get("slug", ""))]

print("PDFs to process:", len(pdfs), flush=True)
manifest = []
for idx, m in enumerate(pdfs, 1):
    url = m["source_url"]
    pdf_path = PDFDIR / f"pdf_{m['id']}.pdf"
    if not pdf_path.exists():
        try:
            r = s.get(url, timeout=90)
            r.raise_for_status()
            if len(r.content) > 30_000_000:
                print("skip huge", m["id"], len(r.content), flush=True)
                continue
            pdf_path.write_bytes(r.content)
        except Exception as e:
            print("download error", m["id"], type(e).__name__, str(e)[:80], flush=True)
            continue
    try:
        doc = pymupdf.open(pdf_path)
    except Exception as e:
        print("open error", m["id"], e, flush=True)
        continue
    page_count = len(doc)
    n_imgs = 0
    seen_xrefs = set()
    for pno in range(page_count):
        page = doc[pno]
        for info in page.get_images(full=True):
            xref = info[0]
            if xref in seen_xrefs:
                continue
            seen_xrefs.add(xref)
            try:
                d = doc.extract_image(xref)
            except Exception:
                continue
            raw = d["image"]
            w, h = d.get("width", 0), d.get("height", 0)
            if len(raw) < 12000 or w < 250 or h < 180:
                continue
            ext = "." + d["ext"].lower()
            if ext not in (".jpg", ".jpeg", ".png", ".webp", ".tiff"):
                continue
            sha = hashlib.sha256(raw).hexdigest()
            fn = f"pdf{m['id']:04d}_p{pno+1:03d}_{xref}_{sha[:10]}{ext}"
            out = DL / fn
            if not out.exists():
                out.write_bytes(raw)
            manifest.append({"file": fn, "pdf_id": m["id"], "pdf_url": url,
                             "pdf_title": re.sub("<[^>]+>", "", m.get("title", {}).get("rendered", "")),
                             "pdf_date": m.get("date", ""), "page": pno + 1, "xref": xref,
                             "w": w, "h": h, "bytes": len(raw), "sha256": sha,
                             "format": d["ext"], "source": "official_pdf_embedded"})
            n_imgs += 1
    doc.close()
    print(f"{idx}/{len(pdfs)} id={m['id']} pages={page_count} images={n_imgs}", flush=True)
    time.sleep(0.1)

out = WORK / "pdf_image_manifest.json"
old = json.loads(out.read_text(encoding="utf-8")) if out.exists() else []
old.extend(manifest)
out.write_text(json.dumps(old, ensure_ascii=False, indent=1), encoding="utf-8")
print("total extracted:", len(manifest))
