#!/usr/bin/env python3
"""Enumerate Casardi-related posts and image URLs from local news WordPress sites."""
import json, re, time
from pathlib import Path
from urllib.parse import urlparse
import requests

WORK = Path(__file__).parent
SITES = {
    "barlettalive": "https://barlettalive.it",
    "news24city": "https://barletta.news24.city",
    "antennasud": "https://www.antennasud.com",
    "barlettaweb24": "https://barlettaweb24.it",
}
QUERIES = ["Casardi", "liceo Casardi", "Casardi Barletta"]
s = requests.Session()
s.headers["User-Agent"] = "Mozilla/5.0 (compatible; CasardiArchiveResearch/1.0)"

def fetch_all(base, endpoint, params):
    out, p = [], 1
    while True:
        try:
            r = s.get(base + endpoint, params={**params, "per_page": 100, "page": p}, timeout=60)
            if r.status_code == 400:
                break
            r.raise_for_status()
            b = r.json()
        except Exception as e:
            print("ERR", base, endpoint, p, type(e).__name__, str(e)[:80], flush=True)
            break
        if not b:
            break
        out.extend(b)
        p += 1
        time.sleep(0.2)
    return out

all_data = {}
for name, base in SITES.items():
    posts = {}
    for q in QUERIES:
        batch = fetch_all(base, "/wp-json/wp/v2/posts", {"search": q})
        for post in batch:
            posts[post["id"]] = post
        print(name, q, "posts:", len(batch), "unique:", len(posts), flush=True)
    media = fetch_all(base, "/wp-json/wp/v2/media", {"search": "Casardi"})
    print(name, "media by search:", len(media), flush=True)
    all_data[name] = {"base": base, "posts": list(posts.values()), "media": media}
    (WORK / f"news_{name}.json").write_text(json.dumps(all_data[name], ensure_ascii=False), encoding="utf-8")

# gather image URLs from rendered content, metadata and media items
records = []
def add(url, source, post_url="", date="", caption=""):
    url = url.replace("http://", "https://").split("?")[0]
    if re.search(r'\.(?:jpg|jpeg|png|webp)(?:$|/)', url, re.I):
        records.append({"url": url, "source": source, "post_url": post_url, "date": date, "caption": caption[:300]})

for name, d in all_data.items():
    for p in d["posts"]:
        html = (p.get("content") or {}).get("rendered", "") + (p.get("excerpt") or {}).get("rendered", "")
        urls = set()
        urls.update(re.findall(r'https?://[^\s"\'<>\\]+?\.(?:jpg|jpeg|png|webp)', html, re.I))
        # srcset candidates
        for m in re.finditer(r'https?://[^\s,]+?\.(?:jpg|jpeg|png|webp)\s+\d+w', html, re.I):
            urls.add(m.group(0).rsplit(" ", 1)[0])
        for u in urls:
            add(u, f"wp_{name}", p.get("link", ""), p.get("date", ""), (p.get("title") or {}).get("rendered", ""))
    for m in d["media"]:
        if (m.get("mime_type") or "").startswith("image/"):
            add(m.get("source_url", ""), f"wp_{name}_media", m.get("link", ""), m.get("date", ""))
    print(name, "posts", len(d["posts"]), "media", len(d["media"]), "image urls so far", len(records), flush=True)

# dedupe by URL
seen = set()
uniq = []
for r in records:
    if r["url"] not in seen:
        seen.add(r["url"])
        uniq.append(r)
(WORK / "news_image_urls.json").write_text(json.dumps(uniq, ensure_ascii=False, indent=1), encoding="utf-8")
print("total unique image URLs:", len(uniq))
