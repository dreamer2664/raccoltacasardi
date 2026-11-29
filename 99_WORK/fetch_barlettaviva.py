#!/usr/bin/env python3
"""Crawl BarlettaViva search results and extract full-size gallery images."""
import concurrent.futures, json, re, time
from pathlib import Path
from urllib.parse import urljoin
import requests

WORK = Path(__file__).parent
BASE = "https://www.barlettaviva.it"
s = requests.Session()
s.headers["User-Agent"] = "Mozilla/5.0 (compatible; CasardiArchiveResearch/1.0)"

def get(url, tries=3):
    for i in range(tries):
        try:
            r = s.get(url, timeout=50)
            r.raise_for_status()
            return r.text
        except Exception as e:
            if i == tries - 1:
                print("ERR", url, type(e).__name__, str(e)[:80], flush=True)
                return None
            time.sleep(2 + 2 * i)

article_links = {}
for query in ["Casardi", "liceo Casardi", "Casardi Barletta"]:
    for page in range(1, 101):
        url = f"{BASE}/cerca/?search={query.replace(' ', '+')}" + (f"&page={page}" if page > 1 else "")
        html = get(url)
        if not html:
            break
        links = re.findall(r'<a href="(/notizie/[^"?#]+/)"', html)
        new = 0
        for l in links:
            full = urljoin(BASE, l)
            if full not in article_links:
                article_links[full] = {"url": full, "query": query, "search_page": page}
                new += 1
        if page % 10 == 0 or new == 0:
            print(query, "page", page, "articles", len(article_links), "new", new, flush=True)
        if new == 0:
            break
        time.sleep(0.15)
print("total articles found:", len(article_links), flush=True)
(WORK / "bv_articles.json").write_text(json.dumps(list(article_links.values()), ensure_ascii=False, indent=1), encoding="utf-8")

image_records = []
def process_article(entry):
    html = get(entry["url"])
    if not html:
        return []
    title_m = re.search(r'<meta property="og:title" content="([^"]*)"', html)
    title = title_m.group(1) if title_m else ""
    date_m = re.search(r'<meta property="article:published_time" content="([^"]*)"', html)
    date = date_m.group(1) if date_m else ""
    # full-size photos from the gallery
    urls = set(re.findall(r'href="(https://barletta\.gocity\.it/library/foto/[^"?]+)"', html))
    # main image, strip bigbox_ prefix to get original when possible
    for u in re.findall(r'(?:src|href)="(https://barletta\.gocity\.it/library/media/[^"?]+)"', html):
        urls.add(u)
        if "/bigbox_" in u:
            urls.add(u.replace("/bigbox_", "/"))
    return [{"url": u.replace("&amp;", "&"), "article_url": entry["url"], "title": title,
             "date": date, "source": "barlettaviva", "query": entry["query"]} for u in urls]

with concurrent.futures.ThreadPoolExecutor(max_workers=6) as ex:
    futs = [ex.submit(process_article, e) for e in article_links.values()]
    for n, fut in enumerate(concurrent.futures.as_completed(futs), 1):
        image_records.extend(fut.result())
        if n % 50 == 0:
            print(n, "articles scanned, image refs", len(image_records), flush=True)

# keep only plausible photo files, skip logos/icons
photo = [r for r in image_records if re.search(r'\.(?:jpg|jpeg|png|webp)(?:$|\?)', r["url"], re.I)
         and not re.search(r'logo|favicon|touch|icona_ufficiale|banner|placeholder', r["url"], re.I)]
seen = set(); uniq = []
for r in photo:
    if r["url"] not in seen:
        seen.add(r["url"]); uniq.append(r)
(WORK / "bv_image_urls.json").write_text(json.dumps(uniq, ensure_ascii=False, indent=1), encoding="utf-8")
print("unique image URLs:", len(uniq))
