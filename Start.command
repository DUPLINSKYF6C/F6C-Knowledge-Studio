#!/bin/bash
set -e
cd "$(dirname "$0")"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
command -v brew >/dev/null || { echo 'Najprv nainštaluj Homebrew z https://brew.sh'; exit 1; }
for dep in python@3.12 ffmpeg deno; do
  brew list --versions "$dep" >/dev/null || brew install "$dep"
done
test -x .venv/bin/python || "$(brew --prefix python@3.12)/bin/python3.12" -m venv .venv
source .venv/bin/activate
python -m pip install -q -r requirements.txt
python -u studio.py
