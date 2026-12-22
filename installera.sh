#!/bin/bash
# Installerar det som behövs på en Mac. Går bra att köra flera gånger. Claude kör det här, se "Första gången" i AGENTS.md.
set -e
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"       # på en ny Mac hittas Homebrew inte annars
[ "$(uname)" = Darwin ] || { echo "Det här fungerar bara på Mac."; exit 1; }
xcode-select -p >/dev/null 2>&1 || { echo "SAKNAS: Apples utvecklarverktyg. Se \"Första gången\" i AGENTS.md."; exit 2; }
command -v brew >/dev/null || { echo "SAKNAS: Homebrew. Se \"Första gången\" i AGENTS.md."; exit 3; }
for p in ffmpeg poppler cairo whisper-cpp; do brew list "$p" >/dev/null 2>&1 || brew install "$p"; done
command -v soffice >/dev/null || brew install --cask libreoffice
# Macens egen Python är för gammal
python3 -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null || { brew install python; hash -r; }
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/pip install -q --disable-pip-version-check -r requirements.txt
ffmpeg -hide_banner -filters 2>/dev/null | grep -q scale_vt || echo "OBS: ffmpeg är för gammal för HDR-filmer från iPhone. Kör: brew upgrade ffmpeg"
# KB-Whisper Large: Kungliga bibliotekets språkmodell för svenskt tal (KBLab, licens Apache 2.0)
M=models/kb-whisper-large-q5_0.bin
if [ ! -f "$M" ]; then
  echo "Hämtar KB-Whisper, Kungliga bibliotekets språkmodell för svenskt tal (1,1 GB) ..."
  mkdir -p models
  curl -fL --progress-bar -o "$M.del" https://huggingface.co/KBLab/kb-whisper-large/resolve/main/ggml-model-q5_0.bin
  mv "$M.del" "$M"
fi
.venv/bin/python -c "from mv import cards, rendera, bildsteg, bildbyten, synk, text; cards.B.logo(190); print('Allt är installerat.')"
