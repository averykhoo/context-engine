#!/bin/bash
# Set up this repo in a Claude Code cloud session (a fresh Linux clone): the engine in a venv, and the pointer the
# plugin's scripts/ce-engine reads. Run from anywhere: `bash tools/cloud_setup.sh`. Safe to run again.
set -eu
root=$(cd "$(dirname "$0")/.." && pwd)
env=${CE_ENV:-$HOME/.venvs/context-engine}
py=$env/bin/python
if command -v uv >/dev/null 2>&1; then
  [ -x "$py" ] || uv venv --quiet --python ">=3.12" "$env"
  uv pip install --quiet --python "$py" pip -e "$root[dev]"  # pip: uv leaves it out, and the gate builds a wheel
else
  [ -x "$py" ] || python3 -m venv "$env"
  "$py" -m pip install --quiet -e "$root[dev]"
fi
# A cloud clone is shallow; the gate and `context-engine` read this repo's whole history.
if [ "$(git -C "$root" rev-parse --is-shallow-repository)" = true ]; then
  git -C "$root" fetch --quiet --unshallow origin || echo "history still shallow: run git fetch --unshallow origin" >&2
fi
mkdir -p "$root/.context-engine"
[ -f "$root/.context-engine/.gitignore" ] || printf '*\n' > "$root/.context-engine/.gitignore"
printf '%s\n' "$py" > "$root/.context-engine/engine-python"
cd "$root"
"$py" -m context_engine lint
echo "engine ready: $py (use it wherever CLAUDE.md names the Windows interpreter)"
