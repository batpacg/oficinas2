#!/usr/bin/env bash
set -euo pipefail

full="$(readlink -f "$0")"
here="$(dirname "$full")"
cd "$here" || exit 1

echo "EcoSorter Service Started!"

python -m http.server &
python ../rec/rec.py &
