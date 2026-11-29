#!/usr/bin/env python3
"""Geometrically verify every candidate against the user's Via d'Aragona reference photos."""
import json
from pathlib import Path
import cv2, numpy as np

WORK = Path(__file__).parent
DL = WORK / "_downloads"
REFDIR = Path(__file__).parent.parent / "00_MASTER_INDEX" / "REFERENZE_UTENTE"
sift = cv2.SIFT_create(nfeatures=1600)
refs = []
for p in sorted(REFDIR.glob("*.jpg")):
    im = cv2.imread(str(p), cv2.IMREAD_GRAYSCALE)
    kp, des = sift.detectAndCompute(im, None)
    refs.append((p.name, kp, des))
bf = cv2.BFMatcher()

all_recs = json.loads((WORK / "all_candidates.json").read_text(encoding="utf-8"))
out = []
for n, r in enumerate(all_recs, 1):
    im = cv2.imread(str(DL / r["file"]), cv2.IMREAD_GRAYSCALE)
    if im is None:
        continue
    if max(im.shape) > 1500:
        sc = 1500 / max(im.shape)
        im = cv2.resize(im, None, fx=sc, fy=sc)
    kp, des = sift.detectAndCompute(im, None)
    best = {"good": 0, "inliers": 0, "ref": ""}
    if des is not None:
        for name, kr, dr in refs:
            m = bf.knnMatch(des, dr, k=2)
            good = [x for x, y in m if x.distance < 0.72 * y.distance]
            inliers = 0
            if len(good) >= 8:
                src = np.float32([kp[x.queryIdx].pt for x in good])
                dst = np.float32([kr[x.trainIdx].pt for x in good])
                _, mask = cv2.findHomography(src, dst, cv2.RANSAC, 5.0)
                if mask is not None:
                    inliers = int(mask.sum())
            if inliers > best["inliers"] or (inliers == best["inliers"] and len(good) > best["good"]):
                best = {"good": len(good), "inliers": inliers, "ref": name}
    rec = dict(r)
    rec["ref_good_matches"] = best["good"]
    rec["ref_inliers"] = best["inliers"]
    rec["ref_file"] = best["ref"]
    out.append(rec)
    if n % 200 == 0:
        print(n, "verified", flush=True)

(WORK / "all_with_reference_matches.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
verified = [x for x in out if x["ref_inliers"] >= 20]
print("geometrically matched to Via d'Aragona:", len(verified))
for x in sorted(verified, key=lambda y: -y["ref_inliers"])[:60]:
    print(f"{x['ref_inliers']:4d} {x['file']:>24s} {x['batch']:>5s} {x.get('w')}x{x.get('h')}")
