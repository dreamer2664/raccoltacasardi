#!/usr/bin/env python3
"""Crawl BarlettaViva category archives to find additional Casardi articles."""
import concurrent.futures, json, re, time
from pathlib import Path
from urllib.parse import urljoin
import requests

WORK = Path(__file__).parent
BASE = "https://www.barlettaviva.it"
CATS = ["scuola-e-formazione", "la-citta", "cronaca", "eventi", "cultura-e-spettacoli",
        "associazioni", "politica", "servizi-sociali", "ambiente-territorio"]
s = requests.Session()
s.headers["User-Agent"] = "Mozilla/5.0 (compatible; CasardiArchiveResearch/1.0)"

def get(url):
    for i in range(3):
        try:
            r = s.get(url, timeout=50)
            r.raise_for_status()
            return r.text
        except Exception:
            time.sleep(1 + i)
    return None

articles = {}
def crawl_cat(cat):
    found = {}
    for page in range(1, 201):
        url = f"{BASE}/notizie/?cat={cat}" + (f"&page={page}" if page > 1 else "")
        html = get(url)
        if not html:
            break
        links = re.findall(r'href="(/notizie/[^"?#]+/)"', html)
        # ignore category root links
        links = [l for l in links if l != "/notizie/"]
        new = 0
        for l in links:
            full = urljoin(BASE, l)
            if full not in found:
                found[full] = cat
                new += 1
        if page % 25 == 0 or new == 0:
            print(cat, page, "articles", len(found), flush=True)
        if new == 0:
            break
        time.sleep(0.1)
    return found

with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
    for result in ex.map(crawl_cat, CATS):
        articles.update(result)

print("all articles:", len(articles), flush=True)
(WORK / "bv_all_articles.json").write_text(json.dumps([{"url": u, "cat": c} for u, c in articles.items()], ensure_ascii=False, indent=1), encoding="utf-8")

# select likely Casardi articles by slug
sel = {u: c for u, c in articles.items() if re.search(r'casardi|liceo|licei|scuola|aula|studenti|maturit|concerto|saggio|open.?day|biblioteca|laboratorio', u, re.I)}
print("selected by slug:", len(sel), flush=True)

# also check article pages for mentions of Casardi in title/meta (concurrent)
existing = {x["url"] for x in json.loads((WORK / "bv_articles.json").read_text(encoding="utf-8"))}
to_check = [u for u in sel if u not in existing]
print("new candidates to check:", len(to_check), flush=True)

def check(url):
    html = get(url)
    if not html:
        return None
    m = re.search(r'<meta property="og:title" content="([^"]*)"', html)
    title = m.group(1) if m else ""
    if re.search(r'casardi', title, re.I) or re.search(r'casardi', html, re.I):
        return {"url": url, "title": title, "cat": sel[url]}
    return None

found = []
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
    for n, res in enumerate(ex.map(check, to_check), 1):
        if res:
            found.append(res)
        if n % 100 == 0:
            print(n, "checked,", len(found), "relevant", flush=True)
(WORK / "bv_extra_articles.json").write_text(json.dumps(found, ensure_ascii=False, indent=1), encoding="utf-8")
print("extra relevant articles:", len(found))
