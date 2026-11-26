#!/usr/bin/env python3
"""Compare every candidate image with the user's ground-truth facade photos."""
import json
from pathlib import Path
import cv2, numpy as np

WORK = Path(__file__).parent
DL = WORK / "_downloads"
REFDIR = Path(__file__).parent.parent / "00_MASTER_INDEX" / "REFERENZE_UTENTE"
refs = []
for p in sorted(REFDIR.glob("*.jpg")):
    im = cv2.imread(str(p), cv2.IMREAD_GRAYSCALE)
    sift = cv2.SIFT_create(nfeatures=1200)
    kp, des = sift.detectAndCompute(im, None)
    refs.append((p.name, kp, des))

all_recs = json.loads((WORK / "all_candidates.json").read_text(encoding="utf-8"))
bf = cv2.BFMatcher()

def score(des, des_ref):
    if des is None or des_ref is None or len(des) < 2 or len(des_ref) < 2:
        return 0, 0
    matches = bf.knnMatch(des, des_ref, k=2)
    good = [m for m, n in matches if m.distance < 0.72 * n.distance]
    return len(good), len(matches)

sift = cv2.SIFT_create(nfeatures=1200)
results = []
for r in all_recs:
    im = cv2.imread(str(DL / r["file"]), cv2.IMREAD_GRAYSCALE)
    if im is None:
        continue
    if max(im.shape) > 1600:
        scale = 1600 / max(im.shape)
        im = cv2.resize(im, None, fx=scale, fy=scale)
    kp, des = sift.detectAndCompute(im, None)
    scores = [score(des, d)[0] for _, _, d in refs]
    results.append({"file": r["file"], "batch": r["batch"], "w": r.get("w"), "h": r.get("h"),
                    "url": r.get("url", r.get("source_url", "")),
                    "article": r.get("article_url", r.get("post_url", "")),
                    "title": r.get("title", ""),
                    "good_matches": max(scores), "all_scores": scores,
                    "cluster_id": r.get("cluster_id")})

results.sort(key=lambda x: -x["good_matches"])
(WORK / "reference_match_scores.json").write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
print("scored", len(results))
for r in results[:40]:
    print(f"{r['good_matches']:4d} {r['file']:>24s} {r['w']}x{r['h']} {r['title'][:50]}")
