---
title: Command Reference
description: Complete CLI reference for every git alp subcommand and flag.
---

## Global Options

```bash
git alp --version
git alp --help
```

---

## Subcommands

### `git alp install`
Installs `git-alp` to `/usr/local/bin` (or `~/.local/bin` if `/usr/local/bin` is not writable) and registers `git config --global alias.alp`.

- `--prefix <dir>`: Custom installation directory.
- `--alias-only`: Only register the global `git alp` alias without copying the script.

---

### `git alp setup`
Interactive wizard to create or update `.alpconfig` in the repository root.

- `--non-interactive`: Apply defaults/flags without stdin prompts.
- `--log-dir <dir>`: Ledger directory name (default: `design-log`).
- `--max-backups <n>`: Number of backup revisions retained in `tmp/` (default: `3`).
- `--allowed-actors <list>`: Comma-separated GitHub actors permitted to run vault updates.
- `--raw-remote <remote>`: Central `rclone` remote for raw files.
- `--export-remote <remote>`: Central `rclone` remote for exported files.
- `--personal-remote <remote>`: Default personal `rclone` remote hint for designers.

---

### `git alp config`
Manages personal credentials **outside Git** in `~/.alp/config` (directory `0700`, file `0600`).

- `--token [value]`: Store personal upload token (prompts securely via `getpass` if value is omitted).
- `--remote <remote:path>`: Personal `rclone` staging remote.
- `--provider <dropbox|s3|local>`: Provider type for ephemeral token-based uploads.
- `--github-user <@handle>`: Your GitHub handle recorded as `AUTHOR`.
- `--show`: Display current configuration with token masked.

---

### `git alp push <raw-file> [export-file]`
Computes `SHA-256` checksums, uploads via `rclone` to personal storage, prompts for `NOTE`, and prepends a `[VERSION: N]` block to the corresponding `.log` file.

- `-m, --note <text>`: Changelog description (skips interactive prompt).
- `--log <path>`: Override target `.log` path.
- `--raw-target <rel-path>`: Override `TARGET_RAW_PATH` in the header.
- `--remote <remote>`: Override personal `rclone` upload remote.
- `--raw-url <url>` / `--export-url <url>`: Use pre-uploaded direct URLs instead of uploading.

---

### `git alp list`
Prints a `grep`-friendly catalog table of all tracked assets in `design-log/`.

```bash
git alp list | grep characters
```

---

### `git alp status`
Displays latest version, date, `AUTHOR`, `LAST_APPROVER`, checksum prefixes, and `NOTE` for every asset.

---

### `git alp fetch <asset-name>`
Downloads a raw editable asset into `Downloaded_Assets/<TARGET_RAW_PATH>` with path traversal prevention and mandatory `SHA-256` verification.

- `--version <N>`: Fetch a specific historical version number.
- `--out-dir <dir>`: Override destination directory (default: `Downloaded_Assets`).

---

### `git alp sync`
Recursively scans `design-log/` and bulk-syncs lightweight exports to `TARGET_EXPORT_PATH` via `rclone`, skipping up-to-date files whose local `SHA-256` already matches.

- `--force`: Re-download and re-verify even if local checksum matches.

---

### `git alp update <log-file>`
Runs the maintainer vaulting pipeline locally: checks `ALLOWED_ACTORS`, verifies temporary downloads against `SHA-256`, rotates up to `MAX_BACKUPS` in `tmp/`, uploads to central Dropbox/S3, and replaces temporary URLs with permanent links.

- `--actor <handle>`: Explicit approver identity.
- `--force`: Bypass `ALLOWED_ACTORS` validation.

---

### `git alp gui` *(or `git alp --gui`)*
Launches the self-contained local **ALP Studio Web GUI** using Python 3's standard `http.server`.

- `--port <port>`: HTTP port to bind (default: `8765`).
- `--host <addr>`: Host address to bind (default: `127.0.0.1`).
- `--no-browser`: Start server without automatically opening a browser tab.
