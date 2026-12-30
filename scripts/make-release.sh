#!/usr/bin/env bash
# Genera el tarball de release en dist/ con su suma SHA-256.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
VERSION="$(tr -d '[:space:]' < "$ROOT/VERSION")"
NAME="control-de-pantalla-$VERSION"
OUT="$ROOT/dist"

cd "$ROOT"
python3 -m unittest discover -s tests -q
rm -rf "$OUT/$NAME" "$OUT/$NAME.tar.gz"
mkdir -p "$OUT/$NAME"
tar --exclude='./build' --exclude='./dist' --exclude='./.git' --exclude='__pycache__' -cf - . \
    | tar -C "$OUT/$NAME" -xf -
tar -C "$OUT" -czf "$OUT/$NAME.tar.gz" "$NAME"
rm -rf "$OUT/$NAME"
(cd "$OUT" && sha256sum "$NAME.tar.gz" > SHA256SUMS.txt)
echo "Release generada:"
ls -lh "$OUT/$NAME.tar.gz" "$OUT/SHA256SUMS.txt"
cat "$OUT/SHA256SUMS.txt"
