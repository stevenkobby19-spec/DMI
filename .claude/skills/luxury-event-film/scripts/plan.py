#!/usr/bin/env python3
"""Lay out an empty edit in the measured rhythm: every slot has a length and a role, no clip yet.

usage: plan.py --length 90 --names "ADA & TUNDE" --studio "YOUR STUDIO" [--music song.mp3] [--music-in 0] -o edit.json
"""
import argparse, json, subprocess, sys
import numpy as np

FPS = 30
# (section, share of film, rhythm, roles). Shares and rhythms measured on the reference.
SECTIONS = [
    ("prologue", .075, "burst", ["aerial or venue wide", "decor", "couple hero", "bride", "party", "couple dancing", "car", "ceremony peak", "embrace"]),
    ("title-studio", None, 1.27, []),
    ("place", .022, 0.93, ["aerial of the city", "venue exterior", "details: shoes, flowers, rings"]),
    ("title-names", None, 1.10, []),
    ("getting-ready", .090, "loose", ["robe or dress detail", "portrait", "groom detail", "groom portrait", "bride at window", "bouquet"]),
    ("couple", .064, "loose", ["couple medium", "couple wide", "hands", "couple through foreground flowers", "veil portrait"]),
    ("arrival", .042, "loose", ["car detail", "bride into car", "window", "convoy", "aerial of venue"]),
    ("ceremony", .060, "loose", ["aisle", "music or choir", "family", "veil lift", "vows", "guests react", "kiss", "congregation wide"]),
    ("party-portraits", .125, "calm", ["couple portrait", "wedding party", "bridesmaids", "groomsmen", "speaker to camera", "bride portrait"]),
    ("venue-reveal", .057, "beat", ["aerial of reception", "entrance decor", "stage", "table settings", "chandeliers"]),
    ("reception", .050, "beat", ["family entrance", "guests smiling", "guests wave to camera", "room wide", "bar or cake table"]),
    ("entrance-dance", .090, "beat", ["couple entrance", "guests filming", "sparklers", "couple dancing", "wedding party dancing", "parents"]),
    ("tribute", .125, "beat", ["couple in low fog", "cake", "couple close", "parents with couple", "family moment", "room wide"]),
    ("second-look", .100, "beat", ["second outfit portrait", "couple dance", "crowd", "MC", "friends dancing", "bouquet toss"]),
    ("black", None, 0.27, []),
    ("after-party", .073, "beat", ["guests dancing under coloured light", "DJ", "guest to camera", "crowd peak", "last look at the couple"]),
    ("end-card", None, 1.73, []),
]


def beat(path, start, length):
    """(period, first beat) of the music in seconds, from its onset strength."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(start), "-t", str(length), "-i", path, "-ac", "1", "-ar", "16000",
                          "-f", "s16le", "-"], capture_output=True)
    if raw.returncode:
        sys.exit(raw.stderr.decode())
    a = np.frombuffer(raw.stdout, np.int16) / 32768
    if len(a) < 16000 * 8:
        sys.exit("need at least 8 seconds of music to find the beat")
    fr = np.lib.stride_tricks.sliding_window_view(a, 1024)[::160] * np.hanning(1024)
    S = np.log1p(100 * np.abs(np.fft.rfft(fr)))
    F = np.maximum(np.diff(S, axis=0), 0).sum(1)
    F = np.maximum(F - np.convolve(F, np.ones(100) / 100, "same"), 0)
    t = np.arange(len(F)) / 100 + .042  # frame centre
    per = np.arange(.40, .80, .0005)
    z = np.array([(F * np.exp(-2j * np.pi * t / p)).sum() for p in per])
    i = int(np.abs(z).argmax())
    p = float(per[i])
    return p, float((-np.angle(z[i]) / (2 * np.pi) * p) % p), float(abs(z[i]) / F.sum())


ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--length", type=float, default=90, help="seconds, 45 or more")
ap.add_argument("--names", required=True)
ap.add_argument("--studio", required=True)
ap.add_argument("--music")
ap.add_argument("--music-in", type=float, default=0)
ap.add_argument("-o", "--out", default="edit.json")
a = ap.parse_args()
if a.length < 45:
    sys.exit("this structure needs 45 s or more; for a shorter cut write edit.json by hand (see SKILL.md)")
period, phase = .584, 0.0
if a.music:
    period, phase, conf = beat(a.music, a.music_in, a.length)
    print(f"music: {60/period:.1f} BPM, beat every {period:.3f}s, clarity {conf:.2f}" + ("  <- weak: check the beat by ear" if conf < .15 else ""))
total = round(a.length * FPS)
fixed = sum(round(r * FPS) for _, s, r, _ in SECTIONS if s is None)
share = sum(s for _, s, _, _ in SECTIONS if s)
shots, t = [], 0
BURST = [18, 11, 8, 4, 4, 4, 4, 7, 12, 14, 22, 8, 7, 15, 4, 4, 4, 4, 4, 4, 16, 4, 4, 4, 4, 4, 4, 17, 7, 6, 10, 9, 9, 7, 11, 12, 6, 8, 4, 4, 4, 13, 12, 18, 17]
LOOSE = [21, 27, 17, 23, 15, 28, 19, 30, 16, 24]
CALM = [29, 27, 33, 31, 25, 32]
BEATS = [1, 1, 1, 2, 1, 1, 1, 1, 2, 1]
debt = 0
for name, s, rhythm, roles in SECTIONS:
    if s is None:
        n = round(rhythm * FPS)
        kind = {"title-studio": {"title": "studio", "text": a.studio}, "title-names": {"title": "names", "text": a.names},
                "end-card": {"title": "end", "text": a.studio}, "black": {"black": True}}[name]
        shots.append({"section": name, "frames": n, **kind})
        t += n
        continue
    end = t + round((total - fixed) * s / share) + debt
    if name == "after-party":
        end = total - round(1.73 * FPS)
    k, start = 0, t
    while t < end - 3:
        if rhythm == "beat":
            step = BEATS[k % len(BEATS)] * period * FPS
            g = phase * FPS
            n = round(g + round((t + step - g) / (period * FPS)) * period * FPS) - t
            if n < 6:
                n += round(period * FPS)
        elif isinstance(rhythm, float):
            n = round(rhythm * FPS)
        else:
            n = {"burst": BURST, "loose": LOOSE, "calm": CALM}[rhythm]
            n = n[k % len(n)]
        left = end - t
        if name == "after-party" or rhythm != "beat":
            if left - n < (4 if rhythm == "burst" else 12):
                n = left
        elif n > left + 9:
            break
        shots.append({"section": name, "frames": n, "role": roles[k % len(roles)], "clip": None, "in": 0.0})
        t, k = t + n, k + 1
    debt = end - t if rhythm == "beat" else 0
edit = {"fps": FPS, "size": [1920, 1080], "music": {"file": a.music, "in": a.music_in} if a.music else None, "voices": [], "shots": shots}
json.dump(edit, open(a.out, "w"), indent=1, ensure_ascii=False)
print(f"{a.out}: {t/FPS:.2f}s, {sum('role' in x for x in shots)} clips to choose")
