#!/bin/bash
# Installerar det som behövs på en Mac. Går bra att köra flera gånger.
set -e
cd "$(dirname "$0")"
[ "$(uname)" = Darwin ] || { echo "Det här fungerar bara på Mac."; exit 1; }
command -v brew >/dev/null || { echo "Installera Homebrew först: https://brew.sh"; exit 1; }
xcode-select -p >/dev/null 2>&1 || { echo "Installera Apples utvecklarverktyg först: xcode-select --install"; exit 1; }
command -v python3 >/dev/null || brew install python
for p in ffmpeg poppler cairo whisper-cpp; do brew list "$p" >/dev/null 2>&1 || brew install "$p"; done
command -v soffice >/dev/null || brew install --cask libreoffice
PY="$(command -v python3)"
[ -x .venv/bin/python ] || "$PY" -m venv .venv
.venv/bin/pip install -q -r requirements.txt
ffmpeg -hide_banner -filters 2>/dev/null | grep -q scale_vt || echo "OBS: din ffmpeg saknar scale_vt. HDR-filmer från iPhone kräver en nyare version: brew upgrade ffmpeg"
M=models/kb-whisper-large-q5_0.bin
if [ ! -f "$M" ]; then
  echo "Hämtar språkmodellen för svenska (1,1 GB) från Kungliga biblioteket ..."
  mkdir -p models
  curl -fL --progress-bar -o "$M.del" https://huggingface.co/KBLab/kb-whisper-large/resolve/main/ggml-model-q5_0.bin
  mv "$M.del" "$M"
fi
.venv/bin/python -c "from mv import cards, rendera, bildsteg, bildbyten, synk, text; cards.B.logo(190); print('Allt är installerat.')"
