#!/usr/bin/env python3
"""Search DuckDuckGo Images with many targeted Italian queries."""
import json, re, time
from pathlib import Path
from urllib.parse import quote_plus
import requests

WORK = Path(__file__).parent
s = requests.Session()
s.headers.update({"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36",
                  "Referer": "https://duckduckgo.com/"})

QUERIES = [
 '"Liceo Casardi" Barletta',
 '"Liceo Classico Casardi" foto',
 '"Casardi Barletta" aule',
 '"Casardi Barletta" interno',
 '"Casardi Barletta" corridoio',
 '"Casardi Barletta" biblioteca',
 '"Casardi Barletta" laboratorio',
 '"Casardi Barletta" palestra',
 '"Casardi Barletta" aula magna',
 '"Liceo Casardi" open day foto',
 '"Liceo Casardi" studenti foto',
 '"Liceo Casardi" cerimonia',
 '"Liceo Casardi" concerto',
 '"Liceo Casardi" saggio',
 '"Liceo Casardi" maturità',
 '"Liceo Casardi" inaugurazione',
 '"Liceo Casardi" ristrutturazione',
 '"Liceo Casardi" edificio storico',
 '"Liceo Casardi" planimetria',
 '"Liceo Casardi" Via Botticelli',
 '"Liceo Casardi" Monastero San Ruggero',
 '"Casardi" Barletta foto 2014',
 '"Casardi" Barletta foto 2018',
 '"Casardi" Barletta foto 2020',
 'site:facebook.com "Casardi" Barletta liceo',
 'site:instagram.com Casardi Barletta liceo',
 'site:youtube.com "Liceo Casardi" Barletta',
 'site:barlettaviva.it Casardi foto',
 'site:barlettalive.it Casardi foto',
 'site:news24.city Casardi Barletta',
 'site:antennasud.com Casardi Barletta',
 '"liceo classico" Barletta interno aule',
 '"A. Casardi" Barletta scuola foto',
]

def get_vqd(q):
    url = "https://duckduckgo.com/?q=" + quote_plus(q) + "&iax=images&ia=images"
    try:
        r = s.get(url, timeout=40)
        m = re.search(r'vqd=["\']?([\d-]+)', r.text)
        if m:
            return m.group(1)
        m = re.search(r'vqd=([^&"\']+)', r.text)
        return m.group(1) if m else None
    except Exception as e:
        print("vqd error", q, e, flush=True)
        return None

results = []
for q in QUERIES:
    vqd = get_vqd(q)
    if not vqd:
        print("no vqd", q, flush=True)
        continue
    try:
        r = s.get("https://duckduckgo.com/i.js", params={
            "l": "it-it", "o": "json", "q": q, "vqd": vqd,
            "f": ",,,", "p": "1"}, timeout=50)
        data = r.json()
    except Exception as e:
        print("search error", q, type(e).__name__, str(e)[:80], flush=True)
        continue
    items = data.get("results", [])
    for it in items:
        results.append({"url": it.get("image", ""), "title": it.get("title", ""),
                        "page_url": it.get("url", ""), "source_domain": it.get("domain", ""),
                        "query": q, "thumbnail": it.get("thumbnail", "")})
    print(f"{len(items):3d} results for {q}", flush=True)
    time.sleep(0.6)

seen = set(); uniq = []
for r in results:
    if not r["url"] or r["url"] in seen:
        continue
    seen.add(r["url"])
    uniq.append(r)
(WORK / "ddg_image_results.json").write_text(json.dumps(uniq, ensure_ascii=False, indent=1), encoding="utf-8")
print("total unique results:", len(uniq))
