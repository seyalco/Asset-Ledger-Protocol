---
title: Installation & Setup
description: Install git-alp, initialize .alpconfig, and securely configure personal upload tokens.
---

## Prerequisites

`git-alp` is engineered with **zero external Python or JavaScript dependencies**. You only need:

- **Python 3.8+** (standard library only)
- **Git**
- **[rclone](https://rclone.org/)** (for cloud upload and sync operations)

---

## 1. Install `git-alp`

Clone the repository (or download `bin/git-alp` from the [GitHub Releases](https://github.com/seyalco/Asset-Ledger-Protocol/releases) page) and run the built-in installer:

```bash
git clone https://github.com/seyalco/Asset-Ledger-Protocol.git
cd Asset-Ledger-Protocol
./bin/git-alp install
```

What `git alp install` does:
1. Copies `git-alp` into `/usr/local/bin` (or `~/.local/bin` if `/usr/local/bin` is not writable) with executable permissions (`0755`).
2. Registers a global Git alias (`git config --global alias.alp`) so `git alp <command>` works in any repository on your system.

Verify the installation:

```bash
git alp --version
git alp --help
```

---

## 2. Initialize a Project (`.alpconfig`)

In the root of your project repository, run the interactive setup wizard:

```bash
git alp setup
```

The wizard creates `.alpconfig` (commit this file to Git so the whole team shares identical rules):

```ini
DESIGN_LOG_DIR=design-log
MAX_BACKUPS=3
ALLOWED_ACTORS=github-actions[bot]
RAW_REMOTE=dropbox:alp-vault/raw
EXPORT_REMOTE=s3:alp-assets/exported
DEFAULT_PERSONAL_REMOTE=my-dropbox:alp-staging
```

You can also run it non-interactively in scripts:

```bash
git alp setup --non-interactive --max-backups 3 --allowed-actors "github-actions[bot],@art-director"
```

---

## 3. Connect Cloud Storage (`git alp auth`)

No manual `rclone` configuration is needed. Run the interactive onboarding wizard (similar to `gh auth login`):

```bash
git alp auth
```

Select your backend:
1. **Dropbox (Browser OAuth):** Runs `rclone authorize "dropbox"`, creates an isolated `alp-dropbox` remote, and saves `~/.alp/config` (`0600`).
2. **S3-Compatible Storage (Cloudflare R2, AWS S3, MinIO):** Prompts for Endpoint, Access Key ID, Secret Access Key, and Bucket Name and builds the `rclone` remote automatically.
3. **Existing `rclone` Remote:** Lists existing remotes on your machine and connects one in seconds.

Every `git alp auth` run finishes with a live **Connection Smoke Test** (upload, readback verify, delete) so you know your storage is ready immediately. Check or clear your session anytime:

```bash
git alp auth status
git alp auth logout
```

*(Prefer manual token entry? `git alp config --token` and `git alp config --show` remain supported.)*

---

## 4. Launch ALP Studio Web GUI

Prefer a visual interface instead of terminal commands? Launch the built-in local web studio:

```bash
git alp gui
```

This opens a self-contained single-page dashboard on `http://127.0.0.1:8765` directly from Python 3's standard `http.server`.
