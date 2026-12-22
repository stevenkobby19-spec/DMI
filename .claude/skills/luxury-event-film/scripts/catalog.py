#!/usr/bin/env python3
"""Index a footage folder: clips.json plus contact sheets to look at. usage: catalog.py FOOTAGE_DIR -o catalog/"""
import argparse, json
from pathlib import Path
import cv2, numpy as np
ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("folder", type=Path); ap.add_argument("-o", "--out", type=Path, default=Path("catalog"))
a = ap.parse_args(); a.out.mkdir(parents=True, exist_ok=True)
files = sorted(p.resolve() for p in a.folder.rglob("*") if p.suffix.lower() in {".mp4", ".mov", ".mxf", ".m4v", ".mkv", ".avi", ".webm"})
info, rows = [], []
for i, p in enumerate(files, 1):
    c = cv2.VideoCapture(str(p)); fps, n = c.get(cv2.CAP_PROP_FPS) or 0, int(c.get(cv2.CAP_PROP_FRAME_COUNT))
    row = np.zeros((151, 6 * 230, 3), np.uint8); got = 0
    for j in range(6):
        c.set(cv2.CAP_PROP_POS_FRAMES, int(n * (j + .5) / 6)); ok, f = c.read()
        if ok:
            r = min(228 / f.shape[1], 130 / f.shape[0]); f = cv2.resize(f, None, fx=r, fy=r, interpolation=cv2.INTER_AREA)
            row[20:20 + f.shape[0], j * 230:j * 230 + f.shape[1]] = f; got += 1
            cv2.putText(row, f"{n*(j+.5)/6/fps:.1f}s", (j * 230 + 170, 14), 0, .4, (160, 160, 160), 1, cv2.LINE_AA)
    if not got: print("unreadable:", p); continue
    cv2.putText(row, f"#{i} {p.name[:22]}", (3, 14), 0, .42, (255, 255, 255), 1, cv2.LINE_AA)
    rows.append(row); info.append({"id": i, "file": str(p), "seconds": round(n / fps, 2), "fps": round(fps, 2), "size": [int(c.get(3)), int(c.get(4))]})
for k in range(0, len(rows), 10): cv2.imwrite(str(a.out / f"clips{k//10+1:03}.jpg"), np.vstack(rows[k:k + 10]), [1, 85])
json.dump(info, open(a.out / "clips.json", "w"), indent=1, ensure_ascii=False); print(f"{len(info)} clips, {-(-len(rows)//10)} sheets in {a.out}")
