#!/usr/bin/env python3
"""Enumerate posts/pages of the official site and collect every referenced media URL."""
import json, re, time
from pathlib import Path
import requests

BASE = "https://www.liceocasardi.edu.it/wp-json/wp/v2"
WORK = Path(__file__).parent
s = requests.Session()
s.headers["User-Agent"] = "CasardiArchiveResearch/1.0"

def all_items(kind):
    out, p = [], 1
    while True:
        try:
            r = s.get(f"{BASE}/{kind}", params={"per_page": 100, "page": p}, timeout=45)
            if r.status_code == 400:
                break
            r.raise_for_status()
            b = r.json()
        except Exception as e:
            print(kind, p, e)
            break
        if not b:
            break
        out.extend(b)
        print(kind, p, len(b), len(out), flush=True)
        p += 1
        time.sleep(0.2)
    return out

data = {k: all_items(k) for k in ("posts", "pages")}
(WORK / "wp_content.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

urls = set()
for kind, items in data.items():
    for it in items:
        for field in ("content", "excerpt", "title"):
            v = (it.get(field) or {}).get("rendered", "") if isinstance(it.get(field), dict) else str(it.get(field) or "")
            urls.update(re.findall(r'https?://[^\s"\'<>]+?\.(?:jpg|jpeg|png|webp|gif)(?:\?[^\s"\'<>]*)?', v, re.I))
(WORK / "wp_content_image_urls.txt").write_text("\n".join(sorted(urls)), encoding="utf-8")
print("pages", len(data["pages"]), "posts", len(data["posts"]), "image urls", len(urls))
