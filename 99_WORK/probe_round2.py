#!/usr/bin/env python3
"""Second-round targeted probes; report only genuinely new article/image URLs."""
import json, re, time
from pathlib import Path
from urllib.parse import urljoin, quote_plus
import requests

W = Path(__file__).parent
s = requests.Session()
s.headers["User-Agent"] = "Mozilla/5.0 (compatible; CasardiArchiveResearch/1.0)"
known_articles = {x["url"] for x in json.loads((W / "bv_all_articles.json").read_text(encoding="utf-8"))}
known_images = set()
for f in ["bv_image_urls.json", "bv_extra_image_urls.json", "news_image_urls.json", "wp_content_image_urls.txt"]:
    p = W / f
    if not p.exists():
        continue
    txt = p.read_text(encoding="utf-8")
    known_images.update(re.findall(r'https?://[^\s"\'<>]+?\.(?:jpg|jpeg|png|webp)', txt, re.I))

QUERIES = [
    "facciata liceo casardi",
    "liceo casardi via d'aragona",
    "sede centrale casardi barletta",
    "ristrutturazione liceo casardi atrio soffitto",
    "liceo casardi planimetria piani",
    "aula magna liceo casardi",
    "laboratori liceo casardi barletta",
]

new_articles, new_images = set(), set()
for q in QUERIES:
    url = "https://www.barlettaviva.it/cerca/?search=" + quote_plus(q)
    try:
        r = s.get(url, timeout=45)
        r.raise_for_status()
        html = r.text
    except Exception as e:
        print("ERR", q, e, flush=True)
        continue
    links = {urljoin("https://www.barlettaviva.it", l) for l in re.findall(r'<a href="(/notizie/[^"?#]+/)"', html)}
    fresh = links - known_articles
    new_articles |= fresh
    imgs = set(re.findall(r'https?://[^\s"\'<>]+?\.(?:jpg|jpeg|png|webp)', html, re.I))
    imgs = {re.sub(r'-\d+x\d+(?=\.)', '', u) for u in imgs}
    fresh_imgs = imgs - known_images
    new_images |= fresh_imgs
    print(f"{q}: articles={len(links)} new_articles={len(fresh)} new_images={len(fresh_imgs)}", flush=True)
    time.sleep(0.4)

# official site WP search across posts and media
for kind in ["posts", "media"]:
    for term in ["facciata", "planimetria", "atrio", "laboratorio"]:
        try:
            r = s.get(f"https://www.liceocasardi.edu.it/wp-json/wp/v2/{kind}",
                      params={"search": term, "per_page": 100}, timeout=45)
            data = r.json() if r.status_code == 200 else []
            print(f"official {kind} '{term}': {len(data) if isinstance(data, list) else 'error'}", flush=True)
        except Exception as e:
            print("ERR official", kind, term, e, flush=True)

(W / "probe_round2_results.json").write_text(json.dumps(
    {"new_articles": sorted(new_articles), "new_images": sorted(new_images)}, ensure_ascii=False, indent=1),
    encoding="utf-8")
print("TOTAL new articles:", len(new_articles), "new images:", len(new_images))
