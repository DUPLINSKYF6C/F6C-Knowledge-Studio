#!/bin/bash
set -eu
cd "$(dirname "$0")"
if [[ "$PWD" == */.system/scripts ]]; then
  root="$(cd ../.. && pwd)"
else
  root="$PWD"
fi
system="$root/.system"
mkdir -p "$root"/{Library/{YouTube,Videos,Documents,Notes,Books,Articles},Knowledge/{General,Photoshop,Blender,Reviews},Manuals,Exports,Skills} "$system"/{models/mlx,temp,cache,config,logs,database}
if [[ "$PWD" == "$system/scripts" && ! -e "$root/Start.command" && ! -L "$root/Start.command" ]]; then
  cat > "$root/Start.command" <<'LAUNCH'
#!/bin/bash
cd "$(dirname "$0")" || exit 1
exec /bin/bash .system/scripts/Start.command
LAUNCH
  chmod +x "$root/Start.command"
fi
for guide in AGENTS.md BRIEF.md; do
  if [[ ! -e "$root/$guide" && ! -L "$root/$guide" ]]; then
    cp -n "context/$guide" "$root/$guide"
  fi
done
if [[ "$PWD" == "$system/scripts" && -f "$root/AGENTS.md" && ! -L "$root/AGENTS.md" ]]; then
  if cmp -s "$root/AGENTS.md" context/AGENTS.md; then
    cat context/web.md >> "$root/AGENTS.md"
  fi
  if cat context/AGENTS.md context/web.md | cmp -s - "$root/AGENTS.md"; then
    cat context/reviews.md >> "$root/AGENTS.md"
  fi
  if cat context/AGENTS.md context/web.md context/reviews.md | cmp -s - "$root/AGENTS.md"; then
    cat context/books.md >> "$root/AGENTS.md"
  fi
fi
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
command -v brew >/dev/null || { echo 'Najprv nainštaluj Homebrew z https://brew.sh'; exit 1; }
for dep in python@3.12 ffmpeg deno; do
  brew list --versions "$dep" >/dev/null || brew install "$dep"
done
export KNOWLEDGE_ROOT="$root" TMPDIR="$system/temp" HF_HOME="$system/cache/huggingface"
export XDG_CACHE_HOME="$system/cache" PIP_CACHE_DIR="$system/cache/pip" DENO_DIR="$system/cache/deno"
venv="$system/.venv"
test -x "$venv/bin/python" || "$(brew --prefix python@3.12)/bin/python3.12" -m venv "$venv"
export PATH="$venv/bin:$PATH"
if ! cmp -s requirements.txt "$venv/.installed"; then
  "$venv/bin/python" -m pip install -q -r requirements.txt
  cp requirements.txt "$venv/.installed"
fi
if [[ "${1:-}" == "--remove-old-whisper" ]]; then
  "$venv/bin/python" -m pip uninstall -y faster-whisper ctranslate2
  "$venv/bin/python" cleanup_cpu.py
  shift
fi
exec "$venv/bin/python" -u studio.py "$@"
