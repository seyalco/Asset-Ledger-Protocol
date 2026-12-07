#!/usr/bin/env bash
set -euo pipefail

DIR="$(cd "$(dirname "$0")" && pwd)"
echo "========================================================"
echo "  Asset Ledger Protocol (ALP) - Desktop Uninstaller"
echo "========================================================"

bash "$DIR/uninstall.sh"

echo ""
if [ -t 0 ]; then
  read -r -p "Press Enter to close..." _ || true
fi
