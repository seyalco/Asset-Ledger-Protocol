---
title: "Developer's Guide"
description: Fast lightweight asset syncing with git alp sync, status checks, and cryptographic supply-chain security.
---

Developers and build pipelines rarely need 500 MB layered `.xcf` or `.blend` files—they only need lightweight, build-ready exports (`.png`, `.webp`, `.fbx`).

---

## 1. Sync All Lightweight Exports

Run `git alp sync` from anywhere inside your repository:

```bash
git alp sync
```

How `sync` optimizes bandwidth and build speed:
- Recursively scans `design-log/**/*.log`.
- Reads `TARGET_EXPORT_PATH`, `EXPORT_URL`, and `EXPORT_SHA256` from the latest `[VERSION: N]` block.
- **Skips up-to-date files:** If a local file already exists at `TARGET_EXPORT_PATH` and its `SHA-256` matches `EXPORT_SHA256`, no network download occurs (`[UP-TO-DATE]`).
- **Bulk-downloads missing or updated exports** via `rclone` (or HTTPS) into a temporary staging file, verifies `SHA-256`, and atomically moves it into place.

To force re-downloading and re-verifying all exports:

```bash
git alp sync --force
```

---

## 2. Inspect Assets & Recent Changes

### Grep-Friendly Catalog (`list`)

```bash
git alp list
git alp list | grep UI
```

Output columns: `ASSET | VER | TARGET_RAW_PATH | TARGET_EXPORT_PATH | LAST_APPROVER`.

### Detailed Summary (`status`)

```bash
git alp status
```

Shows the latest version number, UTC date, contributor `@handle`, `LAST_APPROVER`, checksum prefixes, and changelog `NOTE` for every tracked asset.

---

## 3. Supply-Chain Security Guarantees

Running third-party download links carries risk. ALP enforces strict defense-in-depth before any file touches your working tree:

1. **Mandatory SHA-256 Verification & Instant Purge:** Every downloaded file is hashed in a staging file before replacing the destination. If the computed digest differs from `EXPORT_SHA256` (or `RAW_SHA256` during `fetch`), the downloaded file is **immediately deleted** and `git-alp` exits with a non-zero security error.
2. **Path Traversal Protection:** Any `TARGET_EXPORT_PATH` or `TARGET_RAW_PATH` containing `..`, leading `/`, backslashes `\`, drive letters (`C:`), or escaping symlinks is rejected prior to writing.
3. **Human-Readable Audit Trail:** Because ledgers are plain text in Git, code reviewers can verify `LAST_APPROVER` and checksums directly in Pull Requests before merging.
