#!/bin/sh
# Install vref's tools and speech model (about 1.5 GB) outside the repository. Safe to run again.
set -eu
HOME_DIR="${VREF_HOME:-$HOME/.cache/vref}"
HERE="$(cd "$(dirname "$0")" && pwd)"
URL=https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models
for t in ffmpeg ffprobe curl python3 tar bzip2; do
  command -v "$t" >/dev/null || { echo "missing: $t (install it first)" >&2; exit 1; }
done
mkdir -p "$HOME_DIR/models"
[ -x "$HOME_DIR/venv/bin/python" ] || python3 -m venv "$HOME_DIR/venv"
"$HOME_DIR/venv/bin/python" -m pip install -q --upgrade -r "$HERE/../requirements.txt"
cd "$HOME_DIR/models"
[ -s silero_vad.onnx ] || { curl -fsSL -o vad.part "$URL/silero_vad.onnx" && mv vad.part silero_vad.onnx; }
if [ ! -s sherpa-onnx-whisper-turbo/turbo-tokens.txt ]; then
  curl -fsSL -o turbo.part "$URL/sherpa-onnx-whisper-turbo.tar.bz2"
  rm -rf unpack && mkdir unpack && tar xjf turbo.part -C unpack
  rm -rf sherpa-onnx-whisper-turbo && mv unpack/sherpa-onnx-whisper-turbo . && rm -r unpack turbo.part
fi
echo "vref is ready in $HOME_DIR"
