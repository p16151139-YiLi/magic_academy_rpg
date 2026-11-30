#!/usr/bin/env bash
# Build in an isolated path. Use the Python environment containing Pygame and PyInstaller.
set -euo pipefail
repo="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
dest="$(realpath -m "${1:?Pass a writable build directory}")"
python_bin="${PYTHON_BIN:-python3}"
font=/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc
font_license=/usr/share/doc/fonts-noto-cjk/copyright
mkdir -p "$dest"

cd "$repo"
data_snapshot="$(mktemp -d "$dest/data-snapshot.XXXXXX")"
trap 'rm -rf -- "$data_snapshot"' EXIT
git archive HEAD data | tar -xf - -C "$data_snapshot"
"$python_bin" -m PyInstaller --noconfirm --onedir --name MagicAcademy \
    --distpath "$dest/dist" --workpath "$dest/build" --specpath "$dest" \
    --add-data "$repo/assets:assets" \
    --add-data "$data_snapshot/data:data" \
    --add-data "$repo/gatekeeper_qa/assets/characters/gatekeeper/phase1:gatekeeper_qa/assets/characters/gatekeeper/phase1" \
    --add-data "$font:assets/fonts" \
    --add-data "$font_license:licenses/fonts-noto-cjk" \
    "$repo/main.py"
