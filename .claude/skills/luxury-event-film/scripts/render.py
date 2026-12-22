#!/usr/bin/env python3
"""Render edit.json. usage: render.py edit.json -o film.mp4 [--draft]   (--draft: 960 px wide, fast)"""
import argparse, json, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont

FONTS = Path(__file__).resolve().parent.parent / "fonts"
ap = argparse.ArgumentParser(description=__doc__)
ap.add_argument("edit", type=Path); ap.add_argument("-o", "--out", default="film.mp4"); ap.add_argument("--draft", action="store_true")
a = ap.parse_args()
E = json.loads(a.edit.read_text()); base = a.edit.resolve().parent
FPS = E.get("fps", 30); W, H = E.get("size", [1920, 1080])
if a.draft: H = round(960 * H / W / 2) * 2; W = 960
S = min(W, H) / 718  # the reference is 718 px high; sizes below are in its pixels
L = {"frame": True, "grade": True, **E.get("look", {})}
path = lambda p: str((base / p).resolve())


def problems():
    seen = {}
    for i, s in enumerate(E["shots"]):
        if not isinstance(s.get("frames"), int) or s["frames"] < 1: yield f"shot {i}: frames must be a whole number, 1 or more"; continue
        if "title" in s or s.get("black"): continue
        if not s.get("clip"): yield f"shot {i} ({s.get('section')}, {s.get('role')}): no clip chosen"; continue
        f = path(s["clip"])
        if f not in seen:
            r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True)
            seen[f] = float(r.stdout) if r.returncode == 0 else None
        if seen[f] is None: yield f"shot {i}: cannot read {f}"
        elif s.get("in", 0) + s["frames"] / FPS * s.get("speed", 1) > seen[f] + .02: yield f"shot {i}: runs past the end of {f} ({seen[f]:.2f}s)"
    for x in [E.get("music") or {}, *E.get("voices", [])]:
        if x.get("file") and not Path(path(x["file"])).is_file(): yield f"missing sound {x['file']}"


bad = list(problems())
if bad: sys.exit("\n".join(bad[:25] + ([f"... and {len(bad)-25} more"] if len(bad) > 25 else [])))


def font(name, size, **axes):
    f = ImageFont.truetype(str(FONTS / f"{name}.ttf"), max(6, round(size)))
    ax = f.get_variation_axes()
    want = {"Weight": axes.get("w", 400), "Width": 100}
    f.set_variation_by_axes([want.get(x["name"].decode() if isinstance(x["name"], bytes) else x["name"], x["default"]) for x in ax])
    return f


def line(runs):
    """Draw [(text, font, tracking px)] on one baseline; returns an alpha image cropped to its ink."""
    im = Image.new("L", (W * 2, round(120 * S))); d = ImageDraw.Draw(im); x, y = 20, 80 * S
    for text, f, track in runs:
        for ch in text: d.text((x, y), ch, 255, f, anchor="ls"); x += f.getlength(ch) + track
    return im.crop(im.getbbox())


def title(s):
    k, text = s["title"], s["text"]
    if k == "names": im = line([(text.upper(), font("Mulish", 25 * S, w=300), 17 * S)])
    elif k == "studio": im = line([("A FILM BY ", font("Cinzel", 18 * S, w=400), 1 * S), (text.upper(), font("Archivo", 25 * S, w=700), 0)])
    elif k == "end": im = line([(text.upper(), font("Archivo", 22 * S, w=700), 1 * S)])
    else: sys.exit(f"unknown title kind {k}")
    if im.width > W * .8: im = im.resize((round(W * .8), round(im.height * W * .8 / im.width)), Image.LANCZOS)
    al = np.zeros((H, W), np.float32); y, x = (H - im.height) // 2, (W - im.width) // 2
    al[y:y + im.height, x:x + im.width] = np.asarray(im, np.float32) / 255
    return al[..., None]


def credit(text):
    im = line([(text.upper(), font("Cabin", 24 * S, w=700), .5 * S)])
    al = np.zeros((H, W), np.float32); x, y = round(50 * S), H - round(37 * S) - im.height
    al[y:y + im.height, x:x + im.width] = np.asarray(im, np.float32) / 255
    sh = np.roll(cv2.GaussianBlur(al, (0, 0), 3 * S), round(4 * S), 0) * .7
    return al[..., None], sh[..., None]


def frame_mask():
    q = 4; m = Image.new("L", (W * q, H * q)); i = 11 * S * q
    ImageDraw.Draw(m).rounded_rectangle((i, i, W * q - i, H * q - i), 28 * S * q, 255)
    return np.asarray(m.resize((W, H), Image.LANCZOS), np.float32)[..., None] / 255


def grade(f):
    # Close to the reference by eye: soft contrast, warm mids, greens toward olive, slightly held colour.
    f = cv2.LUT(f, CURVE)
    h = cv2.cvtColor(f, cv2.COLOR_BGR2HSV); h[..., 0] = cv2.LUT(h[..., 0], HUE); h[..., 1] = cv2.LUT(h[..., 1], SAT)
    return cv2.cvtColor(h, cv2.COLOR_HSV2BGR)


x = np.linspace(0, 1, 256); c = x + .07 * np.sin(2 * np.pi * (x - .5)) * (1 - x * .3)
CURVE = np.stack([np.clip(c * g, 0, 1) for g in (.95, 1.0, 1.035)], -1)[None]; CURVE = (CURVE * 255).round().astype(np.uint8)
hx = np.arange(256.); HUE = np.where((hx > 38) & (hx < 85), hx - 8 * np.sin(np.pi * (hx - 38) / 47), hx).round().astype(np.uint8)
SAT = (hx * .94).round().astype(np.uint8)
MASK = frame_mask() if L["frame"] else 1.0


def load(s):
    """The shot's frames, filled to the canvas."""
    n = s["frames"]; sp = s.get("speed", 1); fx, fy = s.get("focus", [.5, .5])
    vf = (s["fix"] + "," if s.get("fix") else "") + (f"setpts=(PTS-STARTPTS)/{sp},fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,"
          f"crop={W}:{H}:(iw-ow)*{fx}:(ih-oh)*{fy},setsar=1")
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(s.get("in", 0)), "-t", f"{(n + 2) / FPS * sp:.4f}", "-i", path(s["clip"]), "-an", "-vf", vf,
                        "-frames:v", str(n), "-pix_fmt", "bgr24", "-f", "rawvideo", "-"], capture_output=True)
    v = np.frombuffer(r.stdout, np.uint8).reshape(-1, H, W, 3)
    if not len(v): sys.exit(f"no picture from {s['clip']} at {s.get('in', 0)}s\n{r.stderr.decode()[-500:]}")
    out = []
    for i in range(n):
        f = v[min(i, len(v) - 1)]; z = s.get("push", 0) / 100
        if z:
            u = i / max(1, n - 1); k = 1 + abs(z) * (u if z > 0 else 1 - u)
            f = cv2.warpAffine(f, np.float32([[k, 0, W / 2 * (1 - k)], [0, k, H / 2 * (1 - k)]]), (W, H), flags=cv2.INTER_LINEAR)
        out.append(grade(f) if L["grade"] and s.get("grade", True) else f)
    return out


DISS = 8
def build(i):
    s = E["shots"][i]
    n = s["frames"]
    if s.get("black"): return [np.zeros((H, W, 3), np.uint8)] * n
    if "title" in s:
        al = title(s); up, dn = (10, 5) if s["title"] != "end" else (6, 0); out = []
        for j in range(n):
            o = min(1, (j + 1) / up, (n - j) / dn if dn else 1)
            out.append((al * o * 235).astype(np.uint8).repeat(3, 2))
        return out
    fr = load(s)
    if s.get("start") == "whip":  # one smeared frame, then sharp
        w = round(90 * S) | 1; fr[0] = cv2.blur(fr[0], (w, 1))
    if s.get("credit"):
        al, sh = credit(s["credit"]); fr = [np.clip(f * (1 - sh) * (1 - al) + 250 * al, 0, 255).astype(np.uint8) for f in fr]
    if L["frame"]: fr = [(f * MASK).astype(np.uint8) for f in fr]
    if s.get("end") == "fade":  # to black over the last frames
        m = min(14, n); fr[-m:] = [(f * (1 - (j + 1) / m)).astype(np.uint8) for j, f in enumerate(fr[-m:])]
    return fr


T = sum(s["frames"] for s in E["shots"]) / FPS
tmp = tempfile.TemporaryDirectory(); snd = f"{tmp.name}/mix.wav"
def sound():
    m, v = E.get("music"), E.get("voices", [])
    if not (m and m.get("file")) and not v: return False
    cmd, fc, vs = ["ffmpeg", "-y", "-hide_banner"], [], []
    for k, x in enumerate(v):
        cmd += ["-ss", str(x.get("in", 0)), *(["-t", str(x["seconds"])] if "seconds" in x else []), "-i", path(x["file"])]
        ms = round(x["at"] * 1000)
        fc.append(f"[{k}:a]aresample=48000,aformat=channel_layouts=stereo,highpass=f=90,loudnorm=I=-16:TP=-2,aresample=48000,afade=t=in:d=0.05,adelay={ms}|{ms}[v{k}]"); vs.append(f"[v{k}]")
    if v: fc.append("".join(vs) + f"amix={len(v)}:normalize=0,apad,atrim=0:{T}[vo]")
    if m and m.get("file"):
        cmd += ["-ss", str(m.get("in", 0)), "-i", path(m["file"])]
        fc.append(f"[{len(v)}:a]aresample=48000,aformat=channel_layouts=stereo,volume={m.get('gain_db', 0)}dB,apad,atrim=0:{T},afade=t=out:st={max(0, T-2):.3f}:d=2[mu]")
        if v: fc += ["[vo]asplit[vo1][key]", "[mu][key]sidechaincompress=threshold=0.03:ratio=5:attack=40:release=500[duck]", "[duck][vo1]amix=2:normalize=0[x]"]
    last = "[x]" if v and m and m.get("file") else "[vo]" if v else "[mu]"
    r = subprocess.run(cmd + ["-filter_complex", ";".join(fc), "-map", last, "-c:a", "pcm_f32le", snd], capture_output=True, text=True)
    if r.returncode: sys.exit(r.stderr[-1500:])
    return True


has = sound(); af = []
if has:
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", snd, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
    lu = float(re.findall(r"I:\s+(\S+) LUFS", r.stderr)[-1])
    af = ["-af", f"volume={-14 - lu:.2f}dB,alimiter=limit=0.89:level=false,aresample=48000", "-c:a", "aac", "-b:a", "256k"] if lu > -69 else ["-c:a", "aac"]
enc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
    *(["-i", snd] if has else []), "-map", "0:v", *(["-map", "1:a"] if has else []), "-vf", "scale=out_color_matrix=bt709:out_range=tv", "-c:v", "libx264", "-preset", "veryfast" if a.draft else "medium",
    "-crf", "23" if a.draft else "17", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", *af, "-movflags", "+faststart", a.out], stdin=subprocess.PIPE)
prev = None
with ThreadPoolExecutor(4) as ex:
    jobs, i = [], 0
    for i in range(len(E["shots"])):
        while len(jobs) < 5 and i + len(jobs) < len(E["shots"]): jobs.append(ex.submit(build, i + len(jobs)))
        fr = jobs.pop(0).result(); s = E["shots"][i]
        if s.get("start") == "dissolve" and prev is not None:
            d = min(DISS, len(fr)); fr = [cv2.addWeighted(prev, 1 - (j + 1) / (d + 1), f, (j + 1) / (d + 1), 0) if j < d else f for j, f in enumerate(fr)]
        for f in fr: enc.stdin.write(f.tobytes())
        prev = fr[-1]
enc.stdin.close()
if enc.wait(): sys.exit("encoding failed")
print(f"{a.out}: {T:.2f}s, {len(E['shots'])} shots, {W}x{H}" + ("" if has else ", no sound"))
