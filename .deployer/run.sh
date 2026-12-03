#!/usr/bin/env bash
set -euo pipefail

: "${SITE_BIND:?SITE_BIND is required}"
if [[ ! "$SITE_BIND" =~ ^127\.0\.0\.1:[0-9]{2,5}$ ]]; then
  printf 'SITE_BIND must be a loopback IPv4 address and port.\n' >&2
  exit 2
fi

# The listing is assembled from blocks/ and committed; refuse to serve a stale one.
python3 -I build.py --check

exec python3 -I .deployer/serve.py "$SITE_BIND"
