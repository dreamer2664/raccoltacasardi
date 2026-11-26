#!/usr/bin/env python3
"""Enumerate all media items from the official Casardi WordPress site."""
import json, time, sys
from pathlib import Path
import requests

BASE = "https://www.liceocasardi.edu.it/wp-json/wp/v2/media"
OUT = Path(__file__).parent / "wp_media.json"
session = requests.Session()
session.headers["User-Agent"] = "CasardiArchiveResearch/1.0 (public archival research)"

def fetch_page(n):
    for attempt in range(4):
        try:
            r = session.get(BASE, params={"per_page": 100, "page": n, "context": "view"}, timeout=45)
            if r.status_code == 400:
                return []
            r.raise_for_status()
            return r.json()
        except Exception as e:
            print(f"page {n} attempt {attempt+1}: {e}", file=sys.stderr)
            time.sleep(2 + attempt * 3)
    return []

items = []
p = 1
while True:
    batch = fetch_page(p)
    if not batch:
        break
    items.extend(batch)
    print(f"page {p}: {len(batch)} items (total {len(items)})", flush=True)
    p += 1
    time.sleep(0.3)

OUT.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"Saved {len(items)} media items to {OUT}")
