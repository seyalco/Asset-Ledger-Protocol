# Asset Ledger Protocol (ALP) — Technical Specification

**Version:** 1.0  
**Status:** Release Standard  
**CLI Tool:** `git-alp` (`git alp <command>`)

---

## 1. Overview & Design Philosophy

The **Asset Ledger Protocol (ALP)** is a lightweight, storage-agnostic, Git-native protocol for versioning and collaborating on large binary design assets (e.g., `.xcf`, `.kra`, `.psd`, `.blend`, `.wav`) alongside source code without bloating the Git repository or requiring Git LFS.

### Core Principles

1. **Decoupled Storage, Unified History:** Git stores only tiny, human-readable text ledgers (`design-log/**/*.log`). Heavy source files and exported build artifacts live in external cloud storage (e.g., Dropbox for large raw files, S3-compatible storage for lightweight exports).
2. **Zero LFS Lock-In:** Deleting old binary versions from cloud storage to save costs never corrupts or breaks the Git repository.
3. **Supply Chain Integrity:** Every asset version records cryptographic `SHA-256` checksums for both raw and exported binaries. Consumers (`git alp fetch`, `git alp sync`) and automation pipelines (`git alp update` / GitHub Actions) verify hashes before accepting any file and immediately purge mismatched downloads.
4. **Verifiable Proof of Work:** Designers contribute through standard Pull Requests against `.log` files. Each version block records the designer's GitHub handle, timestamp, changelog note, and cryptographic hashes—building an immutable, auditable portfolio in Git history.

---

## 2. Repository Layout

```text
<project-root>/
├── .alpconfig                          # Shared team configuration (committed to Git)
├── .github/
│   └── workflows/
│       └── alp-pipeline.yml            # Automated verification & cloud vaulting workflow
├── design-log/                         # Root directory for all asset ledgers
│   ├── characters/
│   │   └── hero.kra.log                # Mirrors raw asset path: characters/hero.kra
│   └── ui/
│       └── main-menu-bg.xcf.log        # Mirrors raw asset path: ui/main-menu-bg.xcf
├── Downloaded_Assets/                  # Local workspace for fetched raw files (gitignored)
└── assets/                             # Local target paths for synced lightweight exports
```

### `design-log/` Directory Mapping Rules

1. Every tracked binary asset MUST have exactly one corresponding `.log` file under `design-log/`.
2. The relative path inside `design-log/` MUST mirror the asset's `TARGET_RAW_PATH` with `.log` appended:
   - Raw asset path `characters/hero.kra` $\rightarrow$ `design-log/characters/hero.kra.log`.
   - Raw asset path `ui/icons/play.xcf` $\rightarrow$ `design-log/ui/icons/play.xcf.log`.
3. Path components inside `design-log/` and target paths MUST be relative POSIX paths (`/` separator) and MUST NOT contain `..`, leading `/`, or drive prefixes.

---

## 3. Standard `.log` File Format

Each `.log` file is UTF-8 encoded plain text divided into two deterministic sections:

1. **Asset Identity Header** (fixed metadata for the asset)
2. **Version History** (algorithmically generated `[VERSION: N]` blocks, ordered reverse-chronologically with the newest version at the top)

### Canonical Format

```text
# ==============================================================================
# ASSET LEDGER PROTOCOL (ALP) - ASSET LOG
# ==============================================================================
TARGET_RAW_PATH: <relative/path/to/raw-file.ext>
TARGET_EXPORT_PATH: <relative/path/to/export-file.png | NONE>
LAST_APPROVER: <@github-handle | PENDING>

# ==============================================================================
# VERSION HISTORY
# ==============================================================================

[VERSION: 2]
DATE: 2026-12-07 06:00:00 UTC
AUTHOR: @sara-designer (Sara Ahmadi)
RAW_SHA256: <64-char lowercase hex sha256>
EXPORT_SHA256: <64-char lowercase hex sha256 | NONE>
RAW_URL: <direct URL or rclone remote URI to raw file>
EXPORT_URL: <direct URL or rclone remote URI to export file | NONE>
NOTE: <single-line description of changes>

[VERSION: 1]
DATE: 2026-12-01 10:15:00 UTC
AUTHOR: @ali-art (Ali Rezaei)
RAW_SHA256: <64-char lowercase hex sha256>
EXPORT_SHA256: NONE
RAW_URL: <direct URL or rclone remote URI to raw file>
EXPORT_URL: NONE
NOTE: Initial base artwork upload.
```

### Field Definitions

#### Header Fields (Asset Identity)

| Field | Required | Description |
| :--- | :---: | :--- |
| `TARGET_RAW_PATH` | Yes | Relative POSIX path representing the canonical raw file location (placed under `Downloaded_Assets/` on `git alp fetch`). |
| `TARGET_EXPORT_PATH` | Yes | Relative POSIX path in the project root where lightweight exports are synced by `git alp sync`, or `NONE` if no export exists. |
| `LAST_APPROVER` | Yes | Identity (GitHub handle or bot, e.g., `@maintainer` or `github-actions[bot]`) that verified and vaulted the latest version, or `PENDING` before approval. |

#### Version Block Fields (`[VERSION: N]`)

- `N` MUST be a positive integer (`1, 2, 3, ...`) increasing monotonically by `1` per revision.
- New version blocks MUST be inserted immediately under the `# VERSION HISTORY` banner (newest first).

| Field | Required | Description |
| :--- | :---: | :--- |
| `DATE` | Yes | UTC timestamp formatted as `YYYY-MM-DD HH:MM:SS UTC`. |
| `AUTHOR` | Yes | Contributor identity, preferably `@github-username (Display Name)` for verifiable Proof of Work. |
| `RAW_SHA256` | Yes | Lowercase 64-character hexadecimal SHA-256 digest of the raw binary. |
| `EXPORT_SHA256` | Yes | Lowercase 64-character hexadecimal SHA-256 digest of the exported binary, or `NONE`. |
| `RAW_URL` | Yes | Download URL (`https://...`, `file://...`) or `rclone` URI (`remote:path`) for the raw binary. |
| `EXPORT_URL` | Yes | Download URL or `rclone` URI (`s3:bucket/...`, `https://...`) for the exported binary, or `NONE`. |
| `NOTE` | Yes | Single-line summary describing the change (newlines normalized to spaces). |

---

## 4. Link Lifecycle & Hybrid Cloud Architecture

ALP uses a **two-stage link lifecycle** combined with **hybrid cloud storage** to optimize cost, UX, and supply-chain security.

```text
  Designer (Local)                  GitHub PR / Main                 Central Vault (CI or `update`)
┌──────────────────┐             ┌────────────────────┐             ┌────────────────────────────────┐
│ 1. Edit raw file │             │ 3. Commit .log     │             │ 4. Download from temp RAW_URL  │
│ 2. `git alp push`│──(temp URL)─▶    with temp URL   │──(merged)───▶ 5. Verify SHA-256 (abort if ≠) │
│    -> hash +     │             │    & SHA-256       │             │ 6. Backup old -> tmp/ (keep 3) │
│    personal      │             │    (Proof of Work) │             │ 7. Upload Raw -> Dropbox       │
│    rclone upload │             └────────────────────┘             │    Upload Export -> S3         │
└──────────────────┘                                                │ 8. Replace temp URL with vault │
                                                                    │    URL + LAST_APPROVER [skip ci]│
                                                                    └────────────────────────────────┘
```

### Stage 1: Temporary Staging & Proof of Work (`git alp push`)
1. The designer modifies the raw file (and optionally renders an export file).
2. `git alp push <raw-file> [export-file]` computes SHA-256 digests locally and uploads the file(s) via `rclone` to the designer's **personal** storage using credentials stored outside Git (`~/.alp/config`).
3. A new `[VERSION: N]` block is written to `design-log/<raw-path>.log` containing the temporary/personal `RAW_URL` (and `EXPORT_URL`), `RAW_SHA256`, `AUTHOR`, `DATE`, and `NOTE`, with `LAST_APPROVER` set to `PENDING`.
4. The designer commits and opens a Pull Request. Even if the central project later deletes old files, the Git commit history preserves the designer's initial link, handle, and SHA-256 as cryptographic Proof of Work.

### Stage 2: Verification, Backup Rotation & Central Vaulting (`alp-pipeline.yml` / `git alp update`)
1. When the PR is merged to `main` (or when a maintainer runs `git alp update <log-file>` manually):
   - The actor is checked against `ALLOWED_ACTORS` in `.alpconfig`.
   - The pipeline downloads the asset from the temporary `RAW_URL` (and `EXPORT_URL` if present).
   - **Mandatory Verification:** Actual SHA-256 digests are compared against `RAW_SHA256` and `EXPORT_SHA256`. Any mismatch aborts the pipeline with a security failure before touching central storage.
   - **Backup Rotation (`tmp/`):** Before replacing existing central objects, previous versions are archived into `<remote>/tmp/` with only the newest `MAX_BACKUPS` (default `3`) retained.
   - **Hybrid Vault Upload:**
     - **Raw File $\rightarrow$ Dropbox:** Free/low-cost egress for large source files fetched occasionally by designers.
     - **Export File $\rightarrow$ S3-Compatible Storage:** High-throughput, bulk-syncable storage for developers running `git alp sync`.
   - **Ledger Purification:** The temporary `RAW_URL` / `EXPORT_URL` in the latest `[VERSION: N]` block are replaced with the permanent central vault URLs, `LAST_APPROVER` is updated, and the `.log` file is committed with `[skip ci]`.

### Stage 3: Consumption (`git alp fetch` & `git alp sync`)
- **Designers (`git alp fetch <asset-name>`):** Downloads the raw source file into `Downloaded_Assets/<TARGET_RAW_PATH>`, validates path safety, and verifies `RAW_SHA256`. On mismatch, the file is deleted immediately.
- **Developers (`git alp sync`):** Recursively scans `design-log/`, skips up-to-date exports whose local SHA-256 already matches `EXPORT_SHA256`, bulk-fetches missing/changed exports to `TARGET_EXPORT_PATH` via `rclone` (or HTTP), and verifies `EXPORT_SHA256`.

### Stage 4: Zero-Friction Onboarding & Media Publishing (`git alp auth` & `git alp publish`)
- **Interactive Onboarding (`git alp auth`):** Guides users through Dropbox browser OAuth (`rclone authorize dropbox`), S3-compatible remote creation (`rclone config create`), or selecting an existing `rclone` remote, stores personal state in `~/.alp/config` (`0600`), and executes a live round-trip **connection smoke test** (upload, readback verify, delete). Supports `status` and `logout`.
- **Direct Media Publishing (`git alp publish <file>`):** Uploads an image or media file to connected cloud/S3 storage, records its `SHA-256` in `design-log/` (preserving ledger integrity), and outputs the direct URL alongside a ready-to-paste Markdown snippet `![alt](url)`.

---

## 5. Configuration Files

### 5.1 Project Configuration (`.alpconfig`)
Committed to the repository root (`KEY=VALUE` format, no secrets):

```ini
DESIGN_LOG_DIR=design-log
MAX_BACKUPS=3
ALLOWED_ACTORS=github-actions[bot]
RAW_REMOTE=dropbox:alp-vault/raw
EXPORT_REMOTE=s3:alp-assets/exported
DEFAULT_PERSONAL_REMOTE=my-dropbox:alp-staging
```

### 5.2 Personal User Configuration (`~/.alp/config`)
Stored exclusively outside the repository with `0600` file permissions (`0700` directory):

```ini
PERSONAL_TOKEN=<personal-storage-access-token>
PERSONAL_REMOTE=my-dropbox:alp-staging
PERSONAL_PROVIDER=dropbox
GITHUB_USERNAME=@your-handle
```

---

## 6. Security Requirements

All compliant ALP implementations MUST enforce the following controls:

1. **Path Traversal Protection:** Reject any `TARGET_RAW_PATH` or `TARGET_EXPORT_PATH` containing `..`, leading `/`, backslashes `\`, null bytes, drive prefixes, or symlinks escaping the intended root (`Downloaded_Assets/` for `fetch`, project root for `sync`).
2. **Mandatory Checksum Verification & Purge-on-Failure:** Never trust remote URLs. Compute SHA-256 on every downloaded artifact and delete the file immediately if the digest differs from the ledger.
3. **Credential Isolation:** Never commit tokens, access keys, or rclone secrets into `.alpconfig` or `design-log/`. Personal tokens reside in `~/.alp/config`; CI secrets reside in GitHub Actions Secrets.
4. **Least-Privilege Vaulting:** Only actors listed in `ALLOWED_ACTORS` may finalize central vault updates.
5. **Infinite-Loop Prevention:** Automated CI commits updating vaulted URLs MUST include `[skip ci]` in the commit message.
