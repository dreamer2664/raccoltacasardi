#!/usr/bin/env python3
"""Register every facade view onto the high-resolution n00047 image and verify feature alignment."""
import json
from pathlib import Path
import cv2, numpy as np

DIR = Path(__file__).parent.parent / "00_MASTER_INDEX" / "EVIDENZE_FACCIATA"
OUT = Path(__file__).parent / "_contact_sheets"
TARGET = DIR / "n00047.jpg"
target = cv2.imread(str(TARGET))
tg = cv2.cvtColor(target, cv2.COLOR_BGR2GRAY)
sift = cv2.SIFT_create(nfeatures=3000)
kt, dt = sift.detectAndCompute(tg, None)
bf = cv2.BFMatcher()

report = []
overlays = []
for p in sorted(DIR.glob("*")):
    if p == TARGET or p.suffix.lower() not in (".jpg", ".jpeg", ".png"):
        continue
    im = cv2.imread(str(p))
    if im is None:
        continue
    g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    k, d = sift.detectAndCompute(g, None)
    m = bf.knnMatch(d, dt, k=2)
    good = [x for x, y in m if x.distance < 0.72 * y.distance]
    inliers, H = 0, None
    if len(good) >= 8:
        src = np.float32([k[x.queryIdx].pt for x in good])
        dst = np.float32([kt[x.trainIdx].pt for x in good])
        H, mask = cv2.findHomography(src, dst, cv2.RANSAC, 4.0)
        if mask is not None:
            inliers = int(mask.sum())
    rec = {"file": p.name, "good": len(good), "inliers": inliers,
           "homography_ready": H is not None}
    if H is not None and inliers >= 8:
        warped = cv2.warpPerspective(im, H, (target.shape[1], target.shape[0]))
        # blend 50/50 with target; aligned architecture appears as single crisp edges
        blend = cv2.addWeighted(target, 0.5, warped, 0.5, 0)
        # edge overlay: target edges red, warped edges cyan -> alignment shows as white/purple
        e1 = cv2.Canny(tg, 60, 160)
        e2 = cv2.Canny(cv2.cvtColor(warped, cv2.COLOR_BGR2GRAY), 60, 160)
        overlay = np.zeros_like(target)
        overlay[:, :, 2] = e1
        overlay[:, :, 1] = e2
        overlay[:, :, 0] = e2
        name = OUT / f"align_{p.stem}.jpg"
        cv2.imwrite(str(name), cv2.resize(blend, (800, 450)))
        name2 = OUT / f"edges_{p.stem}.jpg"
        cv2.imwrite(str(name2), cv2.resize(overlay, (800, 450)))
        overlays.append({"file": name2.name, "local_path": str(name2), "id": p.stem})
    report.append(rec)

(DIR / "registration_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
json.dump(overlays, open(Path(__file__).parent / "overlay_sheet.json", "w"), ensure_ascii=False, indent=1)
for r in report:
    print(r)
