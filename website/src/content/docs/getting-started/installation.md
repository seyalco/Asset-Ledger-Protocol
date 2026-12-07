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

## 3. Configure Personal Credentials (`~/.alp/config`)

Designers configure their personal staging token **outside the Git repository** so secrets are never accidentally committed:

```bash
# Prompts securely without echoing the token to terminal history
git alp config --token

# Set your personal rclone staging path and GitHub handle
git alp config --remote my-dropbox:alp-staging --github-user @your-handle
```

Credentials are stored in `~/.alp/config` with `0600` file permissions inside a `0700` directory. Inspect your masked configuration anytime:

```bash
git alp config --show
```

---

## 4. Launch ALP Studio Web GUI

Prefer a visual interface instead of terminal commands? Launch the built-in local web studio:

```bash
git alp gui
```

This opens a self-contained single-page dashboard on `http://127.0.0.1:8765` directly from Python 3's standard `http.server`.
