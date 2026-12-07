#!/usr/bin/env bash
set -euo pipefail

# Asset Ledger Protocol (git-alp) — Unix Uninstaller (Linux & macOS)
# Usage:
#   curl -fsSL https://github.com/seyalco/Asset-Ledger-Protocol/releases/latest/download/uninstall.sh | bash
#   ./uninstall.sh [--purge-config] [--prefix DIR]

PURGE_CONFIG=0
CUSTOM_PREFIX=""

while [ $# -gt 0 ]; do
  case "$1" in
    --purge-config) PURGE_CONFIG=1; shift ;;
    --prefix) CUSTOM_PREFIX="$2"; shift 2 ;;
    -h|--help)
      echo "Usage: $0 [--purge-config] [--prefix DIR]"
      exit 0
      ;;
    *) echo "[ALP] Unknown option: $1" >&2; exit 1 ;;
  esac
done

remove_if_exists() {
  if [ -e "$1" ] || [ -L "$1" ]; then
    rm -f "$1" && echo "[ALP] Removed: $1"
  fi
}

if [ -n "$CUSTOM_PREFIX" ]; then
  remove_if_exists "$CUSTOM_PREFIX/git-alp"
fi
remove_if_exists "$HOME/.local/bin/git-alp"
if [ -w "/usr/local/bin/git-alp" ]; then
  remove_if_exists "/usr/local/bin/git-alp"
fi
remove_if_exists "$HOME/.alp/bin/git-alp"

if command -v git >/dev/null 2>&1; then
  if git config --global --get-all alias.alp >/dev/null 2>&1; then
    git config --global --unset-all alias.alp || true
    echo "[ALP] Removed global Git alias \`alias.alp\`."
  fi
fi

remove_if_exists "$HOME/.local/share/applications/alp-studio.desktop"
remove_if_exists "$HOME/Desktop/ALP Studio.desktop"
remove_if_exists "$HOME/Desktop/ALP-Studio.desktop"
remove_if_exists "$HOME/Desktop/ALP Studio.command"

if [ "$PURGE_CONFIG" -eq 1 ]; then
  ALP_DIR="${ALP_HOME:-$HOME/.alp}"
  if [ -d "$ALP_DIR" ]; then
    rm -rf "$ALP_DIR"
    echo "[ALP] Purged config directory: $ALP_DIR"
  fi
fi

echo "[ALP] Uninstallation complete."
