#!/usr/bin/env bash
# Build a tagged release and its stable OctoPrint update asset.
set -euo pipefail

if [ "$#" -ne 0 ]; then
  echo "Usage: bash build.sh" >&2
  exit 2
fi

if ! git diff --quiet || ! git diff --cached --quiet; then
  echo "Refusing to build a release from a dirty tracked working tree." >&2
  exit 1
fi

version="$(git describe --exact-match --tags HEAD 2>/dev/null || true)"
if [ -z "$version" ]; then
  echo "Refusing to build: HEAD must have an exact release tag (for example, 26.11.29a1)." >&2
  exit 1
fi

rm -rf dist
mkdir -p dist
python3 -m build --outdir "$(pwd)/dist"

# Keep a stable filename for the Software Update plugin's release URL.
cp dist/*.tar.gz dist/Octoprint-PrusaMmu.tar.gz
echo "Built version $version (plus dist/Octoprint-PrusaMmu.tar.gz)."
