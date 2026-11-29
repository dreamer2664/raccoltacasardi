#!/usr/bin/env python3
"""Curate verified images into the archive folders and build the general database."""
import csv, json, re, shutil, hashlib
from pathlib import Path
from datetime import date

ROOT = Path(__file__).parent.parent
W = ROOT / "99_WORK"
DL = W / "_downloads"

cands = json.loads((W / "all_with_reference_matches.json").read_text(encoding="utf-8"))

# ---- enrich article titles ----
news = json.loads((W / "news_image_urls.json").read_text(encoding="utf-8"))
postmap = {}
for site in ["barlettalive", "news24city", "antennasud", "barlettaweb24"]:
    f = W / f"news_{site}.json"
    if not f.exists():
        continue
    for p in json.loads(f.read_text(encoding="utf-8"))["posts"]:
        postmap[p.get("link", "")] = (re.sub("<[^>]+>", "", p.get("title", {}).get("rendered", "")), p.get("date", ""))
urlmap = {}
for n in news:
    for u in [n["url"]] + n.get("variants", []):
        urlmap[u] = n
for c in cands:
    if c["batch"] == "news" and not c.get("title"):
        for u in [c.get("url"), c.get("canonical_url")] + c.get("variants", [])[:3]:
            n = urlmap.get(u)
            if n and n.get("post_url"):
                t, dt = postmap.get(n["post_url"], ("", ""))
                if t:
                    c["title"] = t
                    c.setdefault("post_date", dt)
                    break
    if c["batch"] == "wp":
        c["title"] = c.get("caption") or c.get("alt") or c.get("title") or ""

# ---- exclusion rules ----
OTHER_VENUE = re.compile(
    r"palazzo madama|teatro duse|palazzo della musica|molfetta|romanae|bologna|"
    r"consiglio regionale|parlamento europeo|roma per la giornata|convegno finale|"
    r"hotel|ristorante|arena di verona|festival|new york|thailandia|lituania|portogallo|"
    r"grecia|svizzera|stati uniti|bari|foggia|andria|trani|canosa|molfetta|monopoli|"
    r"fratelli casardi|guerra civile|ambasciatore|crollo di via|crollo in via|"
    r"premio adolfo|premio federico|crown shyness|film distribution|robotica|"
    r"coppa italia|calcio|partita|allenamento|liceo artistico|de nittis|staffa|"
    r"argelander|liceo fermi|cafiero|sala.regina|gocity.it/library/foto/2016/erasmusplus", re.I)
GRAPHIC = re.compile(
    r"logo|locandina|manifesto|avviso|banner|stemma|qr_?code|icona|bigbox_|"
    r"copertina|locandine|poster|inno|firma|foto_profilo|touch-", re.I)
HISTORICAL = re.compile(r"fratelli casardi|guerra|crollo| storico|1936|1952|1973|prima guerra", re.I)
SAN_RUGGERO = re.compile(r"san ruggero|plesso san|monastero", re.I)
BOTTICELLI = re.compile(r"botticelli", re.I)

def is_graphic(c):
    u = (c.get("url") or "") + " " + (c.get("source_url") or "")
    t = c.get("title") or ""
    if GRAPHIC.search(u):
        return True
    w, h = c.get("w") or 0, c.get("h") or 0
    if w < 400 or h < 300:
        return True
    if w / max(h, 1) > 2.4 or h / max(w, 1) > 2.2:
        return True
    if re.search(r"concerto di natale|auguri|natale 202|buone feste|sciopero|iscrizioni|avviso|maturità 202|esami di stato|quick rilievo", t, re.I):
        return True
    return False

def environment(c):
    text = " ".join([c.get("title") or "", c.get("url") or "", c.get("source_url") or "", c.get("caption") or "", c.get("alt") or ""]).lower()
    rules = [
        (r"bibliotec|libri|lettura|calvino|prestito", "Biblioteca"),
        (r"laborator|informatic|computer|tecnolog|robot|fisica|scienze", "Laboratori"),
        (r"aula magna|concerto|saggio|teatro|recita|orchestra|pianoforte|jazz", "Aula_Magna"),
        (r"palestra|sport|ginnastica", "Aule"),
        (r"segreteria|presidenza|uffici|dirigente|consiglio di classe", "Uffici"),
        (r"corridoi|passaggi|scale|ascensore", "Corridoi"),
        (r"atrio|ingresso|entrata|portone|facciata|esterno|davanti|piazzale|giardino|calcinacci|rivestimento", "Esterni"),
        (r"aula|classe|studenti|lezione|open day|notte del liceo|assemblea|protesta|bagni|cortile", "Aule"),
    ]
    for pat, env in rules:
        if re.search(pat, text):
            return env
    return "Interni_Non_Identificati"

def building(c):
    text = " ".join([c.get("title") or "", c.get("url") or "", c.get("source_url") or ""]).lower()
    if SAN_RUGGERO.search(text):
        return "03_MONASTERO_SAN_RUGGERO"
    if BOTTICELLI.search(text):
        return "02_VIA_BOTTICELLI"
    if c.get("ref_inliers", 0) >= 20:
        return "01_SEDE_CENTRALE"
    if c["batch"] in ("wp", "pdf"):
        return "01_SEDE_CENTRALE"
    if c.get("title") and re.search(r"casardi", c["title"], re.I):
        return "01_SEDE_CENTRALE"
    return "07_NON_CLASSIFICATO"

# Visually verified subsets from the official site and its brochures
WP_VERIFIED = {f"wp{n:04d}" for n in [25,26,27,28,29,30,31,32,33,50,85,86,98,116,
                                       230,231,232,233,234,235,236,237,238,239,240,
                                       241,242,243,244,245]}
PDF_VERIFIED_PREFIXES = ("pdf3064_p002", "pdf3064_p008", "pdf3064_p011", "pdf3064_p012",
                         "pdf2353_p002", "pdf2353_p008", "pdf2353_p011", "pdf2353_p012",
                         "pdf3063_p001_579")

def reliability(c, bld):
    if bld != "01_SEDE_CENTRALE":
        return "MEDIA" if bld.startswith("03_") else "BASSA"
    if c.get("ref_inliers", 0) >= 40:
        return "ALTA"
    if c["batch"] == "wp" and c["file"].split(".")[0] in WP_VERIFIED:
        return "ALTA"
    if c["batch"] == "pdf" and c["file"].startswith(PDF_VERIFIED_PREFIXES):
        return "ALTA"
    if c.get("ref_inliers", 0) >= 20:
        return "MEDIA"
    if c.get("title") and re.search(r"casardi", c["title"], re.I):
        return "MEDIA"
    return "BASSA"

selected = []
rejected = {"other_venue": 0, "graphic": 0, "historical_supplement": 0, "unattributed": 0}
for c in cands:
    if not c.get("cluster_representative"):
        continue
    title = c.get("title") or ""
    if OTHER_VENUE.search(title) or OTHER_VENUE.search(c.get("url", "")):
        rejected["other_venue"] += 1
        continue
    if is_graphic(c):
        rejected["graphic"] += 1
        continue
    if c["batch"] == "wp" and c["file"].split(".")[0] not in WP_VERIFIED:
        rejected["graphic"] += 1
        continue
    if c["batch"] == "pdf" and not c["file"].startswith(PDF_VERIFIED_PREFIXES):
        rejected["historical_supplement"] += 1
        continue
    if HISTORICAL.search(title) and not re.search(r"casardi", title, re.I):
        rejected["historical_supplement"] += 1
        continue
    bld = building(c)
    if bld == "07_NON_CLASSIFICATO" and not re.search(r"casardi", title, re.I):
        rejected["unattributed"] += 1
        continue
    c["building"] = bld
    c["environment"] = environment(c)
    c["reliability"] = reliability(c, bld)
    # Conservative rule: only ALTA and strong-context MEDIA stay in the main-building tree.
    # Everything else is parked as explicitly unverified, per the user's correction about
    # images from other locations being mislabeled as Via d'Aragona.
    strong = re.search(
        r"aula magna del liceo|nelle aule del liceo|aule del liceo casardi|"
        r"davanti al liceo|all'esterno del liceo|sulla scala all'ingresso|"
        r"bagni del liceo|bagni della scuola|calcinacci sul liceo|"
        r"rivestimento dalle mura del liceo|notte del liceo classico|"
        r"apre le porte|open day|sala|consegne|inaugurat", c.get("title") or "", re.I)
    if c["reliability"] == "ALTA" or (c["reliability"] == "MEDIA" and (c.get("ref_inliers", 0) >= 20 or strong)):
        c["building"] = "01_SEDE_CENTRALE"
    else:
        c["building"] = "07_NON_CLASSIFICATO"
        c["environment"] = "Contesto_Casardi_Verifica_Incorso"
        c["reliability"] = "BASSA" if c["reliability"] == "BASSA" else "MEDIA"
    selected.append(c)

print("selected", len(selected), "rejected", rejected)

# assign stable IDs and copy files
selected.sort(key=lambda x: (x["building"], x["environment"], x["file"]))
rows = []
for i, c in enumerate(selected, 1):
    cid = f"CAS-{i:04d}"
    env = c["environment"]
    if c["building"] == "01_SEDE_CENTRALE":
        dest_dir = ROOT / c["building"] / env
    else:
        dest_dir = ROOT / c["building"]
    ext = Path(c["file"]).suffix or ".jpg"
    fname = f"{cid}_{c['building'].split('_')[0]}_{env.upper()}_{i:04d}{ext}"
    dest = dest_dir / fname
    shutil.copy2(DL / c["file"], dest)
    c["archive_path"] = str(dest.relative_to(ROOT))
    c["id"] = cid
    c["archive_filename"] = fname
    pubdate = (c.get("date") or c.get("post_date") or c.get("pdf_date") or "")[:10]
    src = c.get("source_url") or c.get("article_url") or c.get("post_url") or c.get("url") or ""
    rows.append({
        "ID": cid,
        "file_locale": c["archive_path"],
        "url_immagine_originale": c.get("url") or c.get("source_url") or "",
        "url_articolo_post": c.get("article_url") or c.get("post_url") or c.get("link") or "",
        "data_pubblicazione": pubdate,
        "data_download": "2026-11-26",
        "piattaforma": c.get("source") or c.get("batch") or "",
        "edificio": c["building"],
        "ambiente": env,
        "affidabilita": c["reliability"],
        "risoluzione": f"{c.get('w')}x{c.get('h')}",
        "formato": (c.get("format") or Path(c["file"]).suffix).upper(),
        "dettagli_architettonici": f"Img={c.get('w')}x{c.get('h')}; fonte={src[:120]}",
        "tipo": "fotogramma_video" if "fotogramma" in c.get("title", "").lower() else "fotografia_originale",
        "verifica_duplicati": f"cluster={c.get('cluster_id')}; size={c.get('cluster_size')}; rappr={c.get('cluster_representative')}; alt={','.join(c.get('alternatives',[])[:3])}",
        "utilita_3d": "geometria/materiali visibili" if c.get("w", 0) >= 1000 else "riferimento secondario",
        "limitazioni_copyright": "Fonte web pubblica; riutilizzo da verificare con il titolare",
    })

with open(ROOT / "00_MASTER_INDEX" / "images.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
    w.writeheader()
    w.writerows(rows)

md = ["# Database fotografico generale", "",
      f"Totale immagini acquisite e registrate: **{len(rows)}**.",
      "Livelli: ALTA (verificata con le foto di riferimento o documentazione ufficiale), MEDIA (contesto forte), BASSA (ipotesi non verificata).",
      "", "| ID | File | Edificio | Ambiente | Affidabilità | Risoluzione | Fonte |",
      "|---|---|---|---|---|---|---|"]
for r in rows:
    md.append(f"| {r['ID']} | {r['file_locale']} | {r['edificio']} | {r['ambiente']} | {r['affidabilita']} | {r['risoluzione']} | {r['piattaforma']} |")
(ROOT / "00_MASTER_INDEX" / "images.md").write_text("\n".join(md) + "\n", encoding="utf-8")
json.dump({"selected": selected, "rows": rows, "rejected": rejected},
          open(W / "curated.json", "w"), ensure_ascii=False, indent=1)
print("wrote", len(rows), "rows")
