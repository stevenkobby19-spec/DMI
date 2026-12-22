#!/usr/bin/env python3
"""Compare a finished film with its edit and the style's numbers. usage: check.py edit.json film.mp4"""
import json, re, subprocess, sys
import cv2, numpy as np
E = json.load(open(sys.argv[1])); FPS = E["fps"]; S = E["shots"]; bad = []
def say(ok, m): print("ok  " if ok else "FAIL", m); ok or bad.append(m)
c = cv2.VideoCapture(sys.argv[2]); d, prev, n, look, dark = [], None, 0, [], []
while True:
    ok, f = c.read()
    if not ok: break
    g = cv2.resize(f, (160, 90), interpolation=cv2.INTER_AREA).astype(np.int16)
    d.append(0 if prev is None else np.abs(g - prev).mean()); prev = g; dark.append(g.mean() < 8); n += 1
    if n % 10 == 0: look.append((g @ [.114, .587, .299]).mean())
want = sum(s["frames"] for s in S); say(n == want, f"length {n} frames, planned {want}")
cut, t = [], 0
for i, s in enumerate(S):
    hard = i and s.get("start") != "dissolve" and "title" not in s and not s.get("black") and "clip" in S[i - 1] and S[i - 1].get("end") != "fade"
    if hard: cut.append(t)
    t += s["frames"]
d = np.array(d + [0, 0])
miss = [k for k in cut if d[k] < 1.6 * max(d[max(0, k - 1)], d[k + 1], 1) and not d[k] > 12]
say(len(miss) <= .05 * len(cut), f"{len(cut) - len(miss)} of {len(cut)} planned cuts visible" + (f"; look at {[round(k/FPS,2) for k in miss[:10]]}" if miss else ""))
L = [s["frames"] / FPS for s in S if "clip" in s]; med = float(np.median(L))
say(.4 <= med <= .85, f"median shot {med:.2f}s (style: 0.6)")
long = [round(x, 2) for x in L if x > 2.6]; say(not long, f"longest shot {max(L):.2f}s (style: 2.6 or less)")
fav = {}
for s in S:
    if "clip" in s and s["section"] != "prologue": k = (s["clip"], round(s.get("in", 0), 1)); fav[k] = fav.get(k, 0) + 1
say(not [k for k, v in fav.items() if v > 1], "no moment repeated outside the prologue")
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", sys.argv[2], "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
m = re.findall(r"I:\s+(\S+) LUFS", r)
if m: say(abs(float(m[-1]) + 14) < 1.2, f"loudness {m[-1]} LUFS (style: -14)")
else: print("note no sound track")
print(f"note average brightness {np.mean(look):.0f} (reference 83)"); sys.exit(bool(bad))
