#!/usr/bin/env bash
set -euo pipefail

# Asset Ledger Protocol (git-alp) — Unix Installer (Linux & macOS)
# Usage:
#   curl -fsSL https://github.com/seyalco/Asset-Ledger-Protocol/releases/latest/download/install.sh | bash
#   ./install.sh [--desktop] [--prefix DIR] [--local FILE]

ALP_REPO="${ALP_REPO:-seyalco/Asset-Ledger-Protocol}"
ALP_VERSION="${ALP_VERSION:-latest}"
ALP_INSTALL_DIR="${ALP_INSTALL_DIR:-}"
ALP_LOCAL_FILE="${ALP_LOCAL_FILE:-}"
CREATE_DESKTOP=0

while [ $# -gt 0 ]; do
  case "$1" in
    --desktop) CREATE_DESKTOP=1; shift ;;
    --prefix) ALP_INSTALL_DIR="$2"; shift 2 ;;
    --local) ALP_LOCAL_FILE="$2"; shift 2 ;;
    --version) ALP_VERSION="$2"; shift 2 ;;
    -h|--help)
      echo "Usage: $0 [--desktop] [--prefix DIR] [--local FILE] [--version TAG]"
      exit 0
      ;;
    *) echo "[ALP] Unknown option: $1" >&2; exit 1 ;;
  esac
done

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]:-$0}")" 2>/dev/null && pwd || pwd)"
if [ -z "$ALP_LOCAL_FILE" ] && [ -f "$SCRIPT_DIR/git-alp" ]; then
  ALP_LOCAL_FILE="$SCRIPT_DIR/git-alp"
fi

if [ -z "$ALP_INSTALL_DIR" ]; then
  if [ -w "/usr/local/bin" ]; then
    ALP_INSTALL_DIR="/usr/local/bin"
  else
    ALP_INSTALL_DIR="$HOME/.local/bin"
  fi
fi

compute_sha256() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | awk '{print $1}'
  elif command -v shasum >/dev/null 2>&1; then
    shasum -a 256 "$1" | awk '{print $1}'
  else
    python3 -c 'import hashlib,sys; print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$1"
  fi
}

TMP_DIR="$(mktemp -d)"
trap 'rm -rf "$TMP_DIR"' EXIT
STAGED_BIN="$TMP_DIR/git-alp"

if [ -n "$ALP_LOCAL_FILE" ]; then
  if [ ! -f "$ALP_LOCAL_FILE" ]; then
    echo "[ALP] Error: local binary not found: $ALP_LOCAL_FILE" >&2
    exit 1
  fi
  cp "$ALP_LOCAL_FILE" "$STAGED_BIN"
  if [ -f "$SCRIPT_DIR/SHA256SUMS.txt" ]; then
    expected_sha="$(awk '$2 == "git-alp" || $2 == "./git-alp" {print $1; exit}' "$SCRIPT_DIR/SHA256SUMS.txt")"
    if [ -n "$expected_sha" ]; then
      actual_sha="$(compute_sha256 "$STAGED_BIN")"
      if [ "$actual_sha" != "$expected_sha" ]; then
        echo "[ALP] SECURITY ERROR: SHA-256 mismatch for local git-alp!" >&2
        exit 1
      fi
      echo "[ALP] Verified local bundle SHA-256 ($actual_sha)."
    fi
  fi
else
  if [ "$ALP_VERSION" = "latest" ]; then
    BASE_URL="https://github.com/${ALP_REPO}/releases/latest/download"
  else
    BASE_URL="https://github.com/${ALP_REPO}/releases/download/${ALP_VERSION}"
  fi

  echo "[ALP] Downloading git-alp from ${BASE_URL}/git-alp..."
  curl -fsSL -o "$STAGED_BIN" "${BASE_URL}/git-alp"

  SUMS_FILE="$TMP_DIR/SHA256SUMS.txt"
  if curl -fsSL -o "$SUMS_FILE" "${BASE_URL}/SHA256SUMS.txt" 2>/dev/null; then
    expected_sha="$(awk '$2 == "git-alp" || $2 == "./git-alp" {print $1; exit}' "$SUMS_FILE")"
    if [ -n "$expected_sha" ]; then
      actual_sha="$(compute_sha256 "$STAGED_BIN")"
      if [ "$actual_sha" != "$expected_sha" ]; then
        rm -f "$STAGED_BIN"
        echo "[ALP] SECURITY ERROR: SHA-256 mismatch! Expected $expected_sha, got $actual_sha" >&2
        exit 1
      fi
      echo "[ALP] SHA-256 verified: $actual_sha"
    fi
  else
    echo "[ALP] Note: SHA256SUMS.txt not found for release; continuing with downloaded binary."
  fi
fi

mkdir -p "$ALP_INSTALL_DIR"
TARGET_BIN="$ALP_INSTALL_DIR/git-alp"
cp "$STAGED_BIN" "$TARGET_BIN"
chmod 755 "$TARGET_BIN"
echo "[ALP] Installed git-alp to $TARGET_BIN"

# Ensure ~/.local/bin is in PATH for bash/zsh if installed there
if [ "$ALP_INSTALL_DIR" = "$HOME/.local/bin" ]; then
  PATH_LINE='export PATH="$HOME/.local/bin:$PATH"'
  for rc in "$HOME/.bashrc" "$HOME/.zshrc"; do
    if [ -f "$rc" ] || [ "$rc" = "$HOME/.bashrc" ]; then
      touch "$rc"
      if ! grep -Fq '.local/bin' "$rc"; then
        printf '\n# Added by Asset Ledger Protocol (git-alp)\n%s\n' "$PATH_LINE" >> "$rc"
        echo "[ALP] Added ~/.local/bin to PATH in $rc"
      fi
    fi
  done
fi

# Register global `git alp` alias
if command -v git >/dev/null 2>&1; then
  git config --global alias.alp "!$TARGET_BIN"
  echo "[ALP] Registered global Git alias: \`git alp\` -> $TARGET_BIN"
fi

# Optional Desktop Shortcut (ALP Studio Web GUI)
if [ "$CREATE_DESKTOP" -eq 1 ]; then
  OS_NAME="$(uname -s)"
  if [ "$OS_NAME" = "Darwin" ]; then
    mkdir -p "$HOME/Desktop"
    MAC_SC="$HOME/Desktop/ALP Studio.command"
    cat > "$MAC_SC" << EOF
#!/usr/bin/env bash
"$TARGET_BIN" gui
EOF
    chmod 755 "$MAC_SC"
    echo "[ALP] Created macOS Desktop shortcut: $MAC_SC"
  else
    APP_DIR="$HOME/.local/share/applications"
    mkdir -p "$APP_DIR"
    DESKTOP_ENTRY="[Desktop Entry]
Type=Application
Name=ALP Studio
Comment=Asset Ledger Protocol Web GUI
Exec=${TARGET_BIN} gui
Terminal=true
Categories=Development;Graphics;
"
    printf '%s' "$DESKTOP_ENTRY" > "$APP_DIR/alp-studio.desktop"
    chmod 755 "$APP_DIR/alp-studio.desktop"
    echo "[ALP] Created desktop application entry: $APP_DIR/alp-studio.desktop"
    if [ -d "$HOME/Desktop" ]; then
      printf '%s' "$DESKTOP_ENTRY" > "$HOME/Desktop/ALP Studio.desktop"
      chmod 755 "$HOME/Desktop/ALP Studio.desktop"
      echo "[ALP] Created Desktop shortcut: $HOME/Desktop/ALP Studio.desktop"
    fi
  fi
fi

echo "[ALP] Installation complete! Run \`git alp --help\` or \`git alp gui\`."
