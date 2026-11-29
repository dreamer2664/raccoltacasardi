#!/usr/bin/env python3
"""Download original-size images found in Casardi-related news articles."""
import concurrent.futures, hashlib, json, re, time
from pathlib import Path
from urllib.parse import urlsplit
import requests
from PIL import Image

WORK = Path(__file__).parent
DL = WORK / "_downloads"
DL.mkdir(exist_ok=True)
s = requests.Session()
s.headers["User-Agent"] = "Mozilla/5.0 (compatible; CasardiArchiveResearch/1.0)"

records = json.loads((WORK / "news_image_urls.json").read_text(encoding="utf-8"))
groups = {}
for r in records:
    url = r["url"]
    canon = re.sub(r'-\d{2,5}x\d{2,5}(?=\.[a-zA-Z]+$)', '', url)
    g = groups.setdefault(canon, {"url": canon, "variants": [], "sources": [], "posts": [], "dates": []})
    g["variants"].append(url)
    g["sources"].append(r["source"])
    if r.get("post_url"):
        g["posts"].append(r["post_url"])
    if r.get("date"):
        g["dates"].append(r["date"])

print("canonical image groups:", len(groups), flush=True)
items = list(groups.values())

def fetch(item, idx):
    url = item["url"]
    ext = Path(urlsplit(url).path).suffix.lower() or ".jpg"
    if ext not in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
        ext = ".jpg"
    fn = f"n{idx:05d}{ext}"
    path = DL / fn
    candidates = [url] + [v for v in item["variants"] if v != url]
    for u in candidates[:3]:
        try:
            r = s.get(u, timeout=45)
            r.raise_for_status()
            if len(r.content) < 8000:
                continue
            path.write_bytes(r.content)
            with Image.open(path) as im:
                w, h = im.size
                fmt = im.format
            if w < 250 or h < 180:
                continue
            return {"file": fn, "url": u, "canonical_url": url,
                    "variants": item["variants"], "sources": sorted(set(item["sources"])),
                    "posts": sorted(set(item["posts"]))[:5], "dates": sorted(set(item["dates"])),
                    "w": w, "h": h, "bytes": len(r.content), "format": fmt,
                    "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                    "source": "news_article"}
        except Exception:
            continue
    if path.exists():
        path.unlink()
    return None

manifest = []
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
    futs = {ex.submit(fetch, it, i): i for i, it in enumerate(items, 1)}
    for n, fut in enumerate(concurrent.futures.as_completed(futs), 1):
        res = fut.result()
        if res:
            manifest.append(res)
        if n % 100 == 0:
            print(n, "done,", len(manifest), "ok", flush=True)

manifest.sort(key=lambda x: x["file"])
(WORK / "news_download_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
print("downloaded/verified:", len(manifest))
