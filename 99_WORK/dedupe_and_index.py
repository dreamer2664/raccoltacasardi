#!/usr/bin/env python3
"""Hash all downloaded candidate images, detect duplicates and build a unified index."""
import hashlib, json, math
from pathlib import Path
from PIL import Image
import imagehash

WORK = Path(__file__).parent
DL = WORK / "_downloads"
out = WORK / "all_candidates.json"

manifests = ["wp_download_manifest.json", "pdf_image_manifest.json",
             "news_download_manifest.json", "bv_download_manifest.json",
             "bx_download_manifest.json"]
all_recs = []
for fn in manifests:
    p = WORK / fn
    if not p.exists():
        continue
    for r in json.loads(p.read_text(encoding="utf-8")):
        if not r.get("file") or not (DL / r["file"]).exists():
            continue
        r["batch"] = fn.replace("_download_manifest.json", "").replace("_image_manifest.json", "")
        all_recs.append(r)

for r in all_recs:
    p = DL / r["file"]
    if "sha256" not in r:
        r["sha256"] = hashlib.sha256(p.read_bytes()).hexdigest()
    try:
        with Image.open(p) as im:
            r["phash"] = str(imagehash.phash(im.convert("RGB"), hash_size=16))
            r["dhash"] = str(imagehash.dhash(im.convert("RGB"), hash_size=16))
    except Exception as e:
        r["phash"] = None
        r["error"] = str(e)

# exact duplicate groups
by_sha = {}
for r in all_recs:
    by_sha.setdefault(r["sha256"], []).append(r)

# perceptual clusters (union-find) among distinct sha values
def ham(a, b):
    return sum(c1 != c2 for c1, c2 in zip(a, b))

reps = []
for sha, group in by_sha.items():
    reps.append((sha, group[0], group))
parent = list(range(len(reps)))
def find(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i
def union(i, j):
    a, b = find(i), find(j)
    if a != b:
        parent[b] = a

for i in range(len(reps)):
    hi = reps[i][1].get("phash")
    if not hi:
        continue
    for j in range(i + 1, len(reps)):
        hj = reps[j][1].get("phash")
        if not hj:
            continue
        if ham(hi, hj) <= 6:
            union(i, j)

clusters = {}
for i, (sha, rep, group) in enumerate(reps):
    clusters.setdefault(find(i), []).extend(group)

for cid, (root, members) in enumerate(sorted(clusters.items()), 1):
    # best quality representative
    best = max(members, key=lambda x: (x.get("w", 0) * x.get("h", 0), x.get("bytes", 0)))
    for m in members:
        m["cluster_id"] = cid
        m["cluster_representative"] = m["file"] == best["file"]
        m["cluster_size"] = len(members)
        m["alternatives"] = [x["file"] for x in members if x["file"] != m["file"]][:20]

out.write_text(json.dumps(all_recs, ensure_ascii=False, indent=1), encoding="utf-8")
print("files", len(all_recs), "exact-unique", len(by_sha), "perceptual-clusters", len(clusters))
