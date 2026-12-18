#!/usr/bin/env bash
# ============================================================================
# Verify the XR64 ROUTED die.
#
# The die is 347,747,722 B of GDSII -- over GitHub's 100 MiB per-file limit
# for the repository TREE -- so the repository carries the deterministic
# gzip -1 -n derivative and the release carries the same file as an asset.
#
# This script fetches the ASSET, proves the asset's own digest, and proves
# that the DECOMPRESSED bytes are the die the manifest names. Both digests
# are checked; a reader never has to take the release's word for anything.
#
#   ./scripts/verify-routed-die.sh [version]
#
# With no argument it verifies the latest release's asset.
# ============================================================================
set -euo pipefail

REPO="pryzmatpl/xr64"
VERSION="${1:-latest}"

if [ "$VERSION" = "latest" ]; then
  URL="https://github.com/${REPO}/releases/latest/download/top_routed.gds.gz"
else
  URL="https://github.com/${REPO}/releases/download/${VERSION}/top_routed.gds.gz"
fi

MANIFEST="$(dirname "$0")/../gds/routed-die.gds.gz.manifest.json"
[ -f "$MANIFEST" ] || { echo "MISSING: $MANIFEST" >&2; exit 2; }

EXPECT_ASSET=$(python3 -c "import json;print(json.load(open('$MANIFEST'))['assetSha256'])")
EXPECT_SOURCE=$(python3 -c "import json;print(json.load(open('$MANIFEST'))['sourceSha256'])")

TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT
ASSET="$TMP/top_routed.gds.gz"

echo "fetching $URL"
curl -fsSL -o "$ASSET" "$URL"

ACTUAL_ASSET=$(sha256sum "$ASSET" | cut -d' ' -f1)
if [ "$ACTUAL_ASSET" != "$EXPECT_ASSET" ]; then
  echo "FAIL  asset digest: $ACTUAL_ASSET != $EXPECT_ASSET" >&2
  exit 1
fi
echo "OK    asset sha256   $ACTUAL_ASSET"

ACTUAL_SOURCE=$(gzip -dc "$ASSET" | sha256sum | cut -d' ' -f1)
if [ "$ACTUAL_SOURCE" != "$EXPECT_SOURCE" ]; then
  echo "FAIL  source digest: $ACTUAL_SOURCE != $EXPECT_SOURCE" >&2
  exit 1
fi
echo "OK    source sha256  $ACTUAL_SOURCE  (the routed die)"
echo
echo "The routed die is verified. What it is NOT is stated in the manifest's"
echo "notClaimed list and in docs/DIE.md."
