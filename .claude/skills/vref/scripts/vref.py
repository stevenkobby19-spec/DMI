"""Download (or take a local) reference video, transcribe it and break it into shots.

usage: vref URL_OR_FILE [--out DIR] [--lang en] [--threshold 27] [--no-transcript]
"""
import argparse, json, math, os, re, subprocess, sys, wave
from pathlib import Path

ROOT = Path(os.environ.get("VREF_HOME") or Path.home() / ".cache/vref")  # filled by setup.sh
BIN = ROOT / "venv/bin"
MODEL = ROOT / "models/sherpa-onnx-whisper-turbo"


def run(*cmd):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True)
    if r.returncode:
        sys.exit(f"{cmd[0]} failed:\n{r.stderr[-2000:]}")
    return r


def ts(t, sep="."):
    ms = round(t * 1000)
    return f"{ms//3600000:02}:{ms//60000%60:02}:{ms//1000%60:02}{sep}{ms%1000:03}"


def fetch(src, out):
    """Return (video path, output folder, metadata)."""
    if not re.match(r"https?://", src):
        p = Path(src).resolve()
        if not p.is_file():
            sys.exit(f"no such file: {p}")
        d = out / re.sub(r"[^\w.-]+", "_", p.stem)
        d.mkdir(parents=True, exist_ok=True)
        return p, d, {"title": p.stem}
    r = run(BIN / "yt-dlp", "--no-playlist", "--js-runtimes", f"deno:{BIN/'deno'}",
            "-f", "bv*[height<=1080]+ba/b[height<=1080]/b", "--merge-output-format", "mp4",
            "--restrict-filenames", "--write-info-json", "--no-simulate",
            "-o", out / "%(extractor)s-%(id)s/video.%(ext)s",
            "--print", "after_move:filepath", src)
    v = Path(r.stdout.strip().splitlines()[-1])
    info = json.loads((v.parent / "video.info.json").read_text())
    keys = ("title", "uploader", "webpage_url", "upload_date", "view_count", "like_count", "description")
    return v, v.parent, {k: info[k] for k in keys if info.get(k) is not None}


def transcribe(video, d, lang):
    import numpy as np, sherpa_onnx as so
    wav = d / "audio.wav"
    run("ffmpeg", "-y", "-i", video, "-vn", "-ac", 1, "-ar", 16000, "-c:a", "pcm_s16le", wav)
    with wave.open(str(wav)) as w:
        audio = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    rec = so.OfflineRecognizer.from_whisper(
        encoder=str(MODEL / "turbo-encoder.int8.onnx"), decoder=str(MODEL / "turbo-decoder.int8.onnx"),
        tokens=str(MODEL / "turbo-tokens.txt"), language=lang, num_threads=4)
    cfg = so.VadModelConfig()
    cfg.silero_vad.model = str(ROOT / "models/silero_vad.onnx")
    cfg.silero_vad.min_silence_duration = 0.3
    cfg.silero_vad.max_speech_duration = 20  # Whisper takes at most 30 s at a time
    cfg.sample_rate = 16000
    vad = so.VoiceActivityDetector(cfg, buffer_size_in_seconds=60)
    segs = []

    def drain():
        while not vad.empty():
            s = vad.front
            start, samples = s.start / 16000, np.array(s.samples, np.float32)
            vad.pop()
            st = rec.create_stream()
            st.accept_waveform(16000, samples)
            rec.decode_stream(st)
            if text := st.result.text.strip():
                segs.append({"start": round(start, 2), "end": round(start + len(samples) / 16000, 2), "text": text})

    for i in range(0, len(audio), 512):
        vad.accept_waveform(audio[i:i + 512])
        drain()
    vad.flush()
    drain()
    (d / "transcript.json").write_text(json.dumps(segs, indent=1, ensure_ascii=False))
    (d / "transcript.srt").write_text("".join(
        f"{i}\n{ts(s['start'], ',')} --> {ts(s['end'], ',')}\n{s['text']}\n\n" for i, s in enumerate(segs, 1)))
    return segs


def shots(video, d, duration, threshold):
    from scenedetect import ContentDetector, detect
    found = [(a.seconds, b.seconds) for a, b in detect(str(video), ContentDetector(threshold=threshold))]
    found = found or [(0.0, duration)]
    fd = d / "frames"
    fd.mkdir(exist_ok=True)
    for old in [*fd.glob("shot*.jpg"), *d.glob("sheet*.jpg")]:
        old.unlink()
    import cv2
    res = [{"n": i, "start": round(a, 2), "end": round(b, 2), "length": round(b - a, 2),
            "frame": f"frames/shot{i:03}.jpg"} for i, (a, b) in enumerate(found, 1)]
    cap, k = cv2.VideoCapture(str(video)), 0  # one pass: seeking per shot is slow on fast edits
    fps = cap.get(cv2.CAP_PROP_FPS) or 30
    want = {}
    for r, (a, b) in zip(res, found):
        want.setdefault(int((a + b) / 2 * fps), []).append(r)
    last = max(want)
    while k <= last and cap.grab():
        for r in want.get(k, ()):
            _, im = cap.retrieve()
            f = min(1, 960 / max(im.shape[:2]))
            cv2.imwrite(str(d / r["frame"]), cv2.resize(im, None, fx=f, fy=f, interpolation=cv2.INTER_AREA))
        k += 1
    res = [r for r in res if (d / r["frame"]).exists()]
    return res


def sheets(sh, d, cols=4, rows=5, w=400):
    from PIL import Image, ImageDraw, ImageFont
    font = ImageFont.load_default(18)
    for page in range(math.ceil(len(sh) / (cols * rows))):
        part = sh[page * cols * rows:(page + 1) * cols * rows]
        ims = []
        for s in part:
            im = Image.open(d / s["frame"]).convert("RGB")
            im.thumbnail((w, w))
            ims.append(im)
        h = max(i.height for i in ims) + 28
        c = Image.new("RGB", (cols * w, math.ceil(len(part) / cols) * h), "black")
        for k, (s, im) in enumerate(zip(part, ims)):
            x, y = k % cols * w, k // cols * h
            c.paste(im, (x + (w - im.width) // 2, y + 28))
            ImageDraw.Draw(c).text((x + 6, y + 4), f"#{s['n']}  {ts(s['start'])[3:-2]}  ({s['length']:.1f}s)", "white", font)
        c.save(d / f"sheet{page+1:02}.jpg", quality=88)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source")
    ap.add_argument("--out", type=Path, default=Path("references"), help="results folder (default: ./references)")
    ap.add_argument("--lang", default="", help="language code; detected when omitted")
    ap.add_argument("--threshold", type=float, default=27, help="cut sensitivity, lower finds more cuts")
    ap.add_argument("--no-transcript", action="store_true")
    a = ap.parse_args()
    video, d, meta = fetch(a.source, a.out.resolve())
    probe = json.loads(run("ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", video).stdout)
    dur = float(probe["format"]["duration"])
    v = next((s for s in probe["streams"] if s["codec_type"] == "video" and not s.get("disposition", {}).get("attached_pic")), None)
    has_audio = any(s["codec_type"] == "audio" for s in probe["streams"])
    segs = transcribe(video, d, a.lang) if has_audio and not a.no_transcript else []
    sh = shots(video, d, dur, a.threshold) if v else []
    if sh:
        sheets(sh, d)
    L = [f"# {meta.pop('title')}", "", f"- file: {video}", f"- duration: {dur:.1f}s"]
    if v:
        n, m = map(int, v["avg_frame_rate"].split("/"))
        L += [f"- picture: {v['width']}x{v['height']}, {n/m if m else 0:.2f} fps",
              f"- shots: {len(sh)}, average {dur/len(sh):.1f}s"]
    if has_audio:
        e = run("ffmpeg", "-hide_banner", "-i", video, "-vn", "-af", "ebur128", "-f", "null", "-").stderr
        L.append(f"- loudness: {re.findall(r'I:\s+(\S+) LUFS', e)[-1]} LUFS")
    else:
        L.append("- audio: none")
    if segs:
        talk = sum(s["end"] - s["start"] for s in segs)
        words = sum(len(s["text"].split()) for s in segs)
        L.append(f"- speech: {talk:.1f}s, {words} words, {words/talk*60:.0f} words/min while talking")
    L += [f"- {k}: {str(x)[:1500]}" for k, x in meta.items()]
    if sh:
        L += ["", "## Shots", "", "| # | start | length | speech starting in shot |", "|--|--|--|--|"]
        for i, s in enumerate(sh):
            last = i == len(sh) - 1
            said = " ".join(g["text"] for g in segs if (i == 0 or g["start"] >= s["start"]) and (last or g["start"] < s["end"]))
            L.append(f"| {s['n']} | {ts(s['start'])} | {s['length']}s | {said.replace('|', '/')} |")
    L += ["", "## Transcript", ""] + ([f"[{ts(s['start'])}] {s['text']}" for s in segs] or ["(no speech transcribed)"])
    (d / "report.md").write_text("\n".join(L) + "\n")
    (d / "shots.json").write_text(json.dumps(sh, indent=1))
    print(d)


main()
