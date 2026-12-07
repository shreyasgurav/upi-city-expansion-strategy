#!/usr/bin/env bash
# Downloads the PhonePe Pulse repo into data/raw/pulse, pinned to the commit used for this analysis.
# The other inputs (district map, Wikipedia census pages) are small and are already in data/external/.
set -euo pipefail
PULSE_COMMIT=1239e9fa2c930c9a985c8bc9ab7d68da23e0b71c   # 30 Nov 2026, data up to 2026 Q3
DEST="$(dirname "$0")/../data/raw/pulse"
if [ ! -d "$DEST/.git" ]; then
  git clone https://github.com/PhonePe/pulse.git "$DEST"
fi
git -C "$DEST" fetch --quiet origin
git -C "$DEST" checkout --quiet "$PULSE_COMMIT"
echo "PhonePe Pulse ready at $DEST ($(git -C "$DEST" log -1 --format=%cd))"
