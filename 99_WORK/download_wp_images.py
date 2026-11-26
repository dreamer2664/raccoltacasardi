#!/usr/bin/env python3
"""Download candidate images from the official site (media API + post/page HTML)."""
import hashlib, json, re, time
from pathlib import Path
import requests
from PIL import Image

WORK = Path(__file__).parent
DL = WORK / "_downloads"
DL.mkdir(exist_ok=True)
s = requests.Session()
s.headers["User-Agent"] = "CasardiArchiveResearch/1.0"

media = json.loads((WORK / "wp_media.json").read_text(encoding="utf-8"))
records = []
seen_urls = set()

def add(url, source, post_date="", caption="", alt="", post_url=""):
    url = url.split("?")[0]
    if url in seen_urls:
        return
    seen_urls.add(url)
    records.append({"url": url, "source": source, "post_date": post_date,
                    "caption": re.sub("<[^>]+>", "", caption or "")[:500],
                    "alt": alt or "", "post_url": post_url})

for m in media:
    if (m.get("mime_type") or "").startswith("image/"):
        add(m["source_url"], "wp_media_api", m.get("date", ""), m.get("caption", {}).get("rendered", ""),
            m.get("alt_text", ""), m.get("link", ""))

for line in (WORK / "wp_content_image_urls.txt").read_text(encoding="utf-8").splitlines():
    if line.strip():
        add(line.strip(), "wp_page_html")

print("candidate URLs:", len(records))
manifest = []
for i, rec in enumerate(records, 1):
    url = rec["url"]
    ext = Path(url.split("?")[0]).suffix.lower() or ".jpg"
    if ext not in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
        ext = ".jpg"
    fn = f"wp{i:04d}{ext}"
    path = DL / fn
    if path.exists() and path.stat().st_size > 0:
        pass
    else:
        try:
            r = s.get(url, timeout=45)
            r.raise_for_status()
            if len(r.content) < 3000:
                rec["note"] = "too small / likely icon"
                continue
            path.write_bytes(r.content)
        except Exception as e:
            rec["note"] = f"download failed: {type(e).__name__}: {str(e)[:100]}"
            continue
        time.sleep(0.1)
    try:
        with Image.open(path) as im:
            w, h = im.size
            rec["w"], rec["h"] = w, h
            rec["format"] = im.format
    except Exception as e:
        rec["note"] = f"unreadable image: {e}"
        continue
    rec["file"] = fn
    rec["bytes"] = path.stat().st_size
    rec["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest.append(rec)
    if i % 50 == 0:
        print(i, "processed", len(manifest), "ok", flush=True)

(WORK / "wp_download_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")
print("downloaded/verified:", len(manifest))
