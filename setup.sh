#!/bin/sh
# One-time setup in a fresh workspace: python deps + Kokoro Hindi voice model (~350 MB from GitHub releases)
set -e
cd "$(dirname "$0")/engine"
pip install --break-system-packages -q kokoro-onnx soundfile opencv-python-headless pillow numpy 2>&1 | grep -v -i warning | tail -2 || true
mkdir -p models
for f in kokoro-v1.0.onnx voices-v1.0.bin; do
  [ -s models/$f ] || curl -sSL -m 600 -o models/$f https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/$f
done
python3 -c "from PIL import features; assert features.check('raqm'), 'Pillow needs raqm for Hindi text'"
fc-list | grep -q FreeSansBold || { echo 'FreeSans font missing: apt-get install -y fonts-freefont-ttf'; exit 1; }
echo setup-ok
