#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
echo "========================================================"
echo "  Asset Ledger Protocol (ALP) - Desktop Installer"
echo "========================================================"

if [ -f "$DIR/git-alp" ]; then
  bash "$DIR/install.sh" --desktop --local "$DIR/git-alp"
else
  bash "$DIR/install.sh" --desktop
fi

echo ""
if [ -t 0 ]; then
  read -r -p "Press Enter to close..." _ || true
fi
