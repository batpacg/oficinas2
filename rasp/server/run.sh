#!/usr/bin/env bash
set -euo pipefail

full="$(readlink -f "$0")"
here="$(dirname "$full")"
cd "$here" || exit 1

echo "EcoSorter Service Started!"
echo "  Info:"
echo "    PWD: $PWD"
echo "-----------------------------------------------"
echo

python take-pic.py &
python -m http.server &

echo -e "Jobs:\n$(jobs)"

echo "-----------------------------------------------"
echo
