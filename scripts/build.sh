#!/usr/bin/env bash
# Baut das installierbare Plugin-ZIP: dist/stock_alarm-<version>.zip
set -euo pipefail
cd "$(dirname "$0")/.."

VERSION=$(python3 -c 'import json; print(json.load(open("stock_alarm/plugin.json"))["version"])')
OUT="dist/stock_alarm-${VERSION}.zip"

mkdir -p dist
rm -f "$OUT"
find stock_alarm -name '__pycache__' -type d -prune -exec rm -rf {} +
zip -q -r -X "$OUT" stock_alarm -x '*.pyc' '*/.DS_Store'
echo "$OUT"
