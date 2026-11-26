import time
#!/usr/bin/env python3
"""Download images from a URL manifest produced by one of the scrapers."""
import concurrent.futures, hashlib, json, re, sys
from pathlib import Path
from urllib.parse import urlsplit
import requests
from PIL import Image

WORK = Path(__file__).parent
DL = WORK / "_downloads"
DL.mkdir(exist_ok=True)
inp = Path(sys.argv[1])
prefix = sys.argv[2]
out = WORK / f"{prefix}_download_manifest.json"
s = requests.Session()
s.headers["User-Agent"] = "Mozilla/5.0 (compatible; CasardiArchiveResearch/1.0)"

records = json.loads(inp.read_text(encoding="utf-8"))
if isinstance(records, dict):
    records = list(records.values())

def fetch(item, idx):
    url = item["url"]
    ext = Path(urlsplit(url.split("?")[0]).path).suffix.lower() or ".jpg"
    if ext not in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
        ext = ".jpg"
    fn = f"{prefix}{idx:05d}{ext}"
    path = DL / fn
    for attempt in range(2):
        try:
            r = s.get(url, timeout=45)
            r.raise_for_status()
            if len(r.content) < 8000:
                return None
            path.write_bytes(r.content)
            with Image.open(path) as im:
                w, h, fmt = im.size[0], im.size[1], im.format
            if w < 250 or h < 180:
                path.unlink(missing_ok=True)
                return None
            rec = dict(item)
            rec.update({"file": fn, "w": w, "h": h, "format": fmt,
                        "bytes": len(r.content), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
                        "downloaded_at": "2026-11-26"})
            return rec
        except Exception:
            if attempt == 1:
                path.unlink(missing_ok=True)
                return None
            time.sleep if False else None

manifest = []
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as ex:
    futs = {ex.submit(fetch, it, i): i for i, it in enumerate(records, 1)}
    for n, fut in enumerate(concurrent.futures.as_completed(futs), 1):
        res = fut.result()
        if res:
            manifest.append(res)
        if n % 100 == 0:
            print(n, "done,", len(manifest), "ok", flush=True)
manifest.sort(key=lambda x: x["file"])
out.write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
print("downloaded/verified:", len(manifest))
