# Asset Ledger Protocol (`git-alp`)

[![Release](https://img.shields.io/github/v/release/seyalco/Asset-Ledger-Protocol?style=flat-square&color=6366f1)](https://github.com/seyalco/Asset-Ledger-Protocol/releases/latest)
[![License](https://img.shields.io/github/license/seyalco/Asset-Ledger-Protocol?style=flat-square)](LICENSE.md)
[![Release Workflow](https://github.com/seyalco/Asset-Ledger-Protocol/actions/workflows/release.yml/badge.svg)](https://github.com/seyalco/Asset-Ledger-Protocol/actions/workflows/release.yml)
[![Docs Workflow](https://github.com/seyalco/Asset-Ledger-Protocol/actions/workflows/deploy-docs.yml/badge.svg)](https://github.com/seyalco/Asset-Ledger-Protocol/actions/workflows/deploy-docs.yml)
[![Docs Website](https://img.shields.io/badge/docs-GitHub%20Pages-0ea5e9?style=flat-square)](https://seyalco.github.io/Asset-Ledger-Protocol/)
[![Discussions](https://img.shields.io/github/discussions/seyalco/Asset-Ledger-Protocol?style=flat-square)](https://github.com/seyalco/Asset-Ledger-Protocol/discussions)

> **Versioned binary assets, provable designer ownership. Zero Git LFS bloat.**

**Official Documentation:** [https://seyalco.github.io/Asset-Ledger-Protocol/](https://seyalco.github.io/Asset-Ledger-Protocol/)

**Asset Ledger Protocol (ALP)** is a lightweight, open-source, storage-agnostic Git extension (`git alp`) and CI/CD ledger specification for collaborating on heavy binary design files (`.xcf`, `.kra`, `.psd`, `.blend`, `.wav`, etc.) alongside source code—without inflating your Git repository, paying for Git LFS bandwidth, or obscuring designer contributions.

---

## Motivation: Why ALP Exists

The idea behind ALP was born out of real-world frustration while authoring structured books and technical publications in **ConTeXt** inside Git repositories.

Text sources, build scripts, and code lived effortlessly in Git. Yet the moment visual artwork entered the project—high-resolution layered `.xcf` and `.kra` illustrations, `.blend` scenes, and rendered figures—collaboration hit a wall:

1. **Git chokes on large binaries:** Storing multi-hundred-megabyte source files directly in Git turns a nimble codebase into a multi-gigabyte download that slows down every clone and pull.
2. **Designers and developers work in different worlds:** Coders want fast text diffs and lightweight build assets; designers want to iterate on layered source files without interfering with code commits or wrestling with complex LFS servers.
3. **Designers deserve verifiable Proof of Work:** Developers build public portfolios through green-square Git commits and merged Pull Requests. Designers, by contrast, often have their contributions overwritten in shared cloud folders or buried in chat discussions—leaving no auditable record on GitHub of what they created or improved.

**ALP bridges these two worlds** without expensive infrastructure: Git tracks only tiny plain-text `.log` ledgers (`design-log/`), heavy source files stay on affordable or free cloud storage (Dropbox / S3 via `rclone`), and every merged `.log` Pull Request permanently records the designer's handle, changelog note, and cryptographic `SHA-256` digest as **public Proof of Work**.

---

## ALP vs. Git LFS

| Capability | Git LFS | Asset Ledger Protocol (`git-alp`) |
| :--- | :--- | :--- |
| **Repository Footprint** | Pointer files + local LFS object cache bloat | Tiny, human-readable `.log` text files (a few KB) |
| **Hosting Cost** | Tied to Git host storage & egress quotas | **Zero Git storage cost**; use Dropbox (free egress) + any S3 storage |
| **Git Host Independence** | Migrating LFS objects across hosts is painful | 100% portable—text ledgers migrate with a normal `git push` |
| **Deleting Old Versions** | Purging old LFS objects can break historical checkouts | Safe; pruning old cloud versions never breaks Git history |
| **Supply-Chain Security** | Content-addressed pointers only | **Mandatory `SHA-256` check** on every fetch/sync (instant purge on mismatch) + path traversal protection |
| **Designer Portfolio & Credit** | Generic binary blob commits | Structured `[VERSION: N]` ledger with `@author`, `NOTE`, `LAST_APPROVER`, and `SHA-256` |

---

## Architecture at a Glance

ALP separates **Asset Ledgers** (in Git) from **Binary Storage** (via `rclone`):

- **`design-log/**/*.log`** — Plain-text ledgers mirroring your asset directory layout. Each `.log` file defines `TARGET_RAW_PATH`, `TARGET_EXPORT_PATH`, `LAST_APPROVER`, and reverse-chronological `[VERSION: N]` blocks.
- **Hybrid Cloud Storage:**
  - **Raw Editable Files (`.kra`, `.xcf`, `.blend`) $\rightarrow$ Dropbox** (generous bandwidth when designers run `git alp fetch`).
  - **Lightweight Exports (`.png`, `.webp`, `.fbx`) $\rightarrow$ S3-Compatible Storage** (MinIO, Cloudflare R2, AWS S3) for fast bulk `git alp sync` by developers.
- **Two-Stage Link Lifecycle:** Designers push using a temporary personal upload link; upon merge, [alp-pipeline.yml](.github/workflows/alp-pipeline.yml) (or `git alp update`) verifies the `SHA-256`, archives up to `MAX_BACKUPS` (default `3`) previous copies in `tmp/`, vaults the verified binaries into central storage, and rewrites the latest version block with permanent vault URLs (`[skip ci]`).

---

## Quick Start

### Prerequisites
- **Python 3.8+** (standard library only — zero external Python packages)
- **Git**
- **[rclone](https://rclone.org/)** (configured for your cloud remotes)

### 1. Installation & Uninstallation

#### One-Line Terminal Install (Recommended)

**Linux & macOS (downloads from GitHub Releases and verifies `SHA-256`):**
```bash
curl -fsSL https://github.com/seyalco/Asset-Ledger-Protocol/releases/latest/download/install.sh | bash
```

**Windows (PowerShell):**
```powershell
irm https://github.com/seyalco/Asset-Ledger-Protocol/releases/latest/download/install.ps1 | iex
```

#### Double-Click Desktop Install (Non-Technical Designers)
Download the bundle for your OS from [GitHub Releases](https://github.com/seyalco/Asset-Ledger-Protocol/releases/latest):
- **Windows:** Extract `ALP-Desktop-Windows.zip` and double-click **`Install-ALP.bat`** — creates an **ALP Studio** shortcut on your Desktop that launches `git alp gui` directly.
- **macOS / Linux:** Extract `ALP-Desktop-Unix.tar.gz` and double-click **`Install-ALP.command`**.

#### From Source
```bash
git clone https://github.com/seyalco/Asset-Ledger-Protocol.git
cd Asset-Ledger-Protocol
./bin/git-alp install
```

#### Uninstallation
Remove `git-alp`, the global `git alp` alias, and Desktop shortcuts anytime (pass `--purge-config` / `-PurgeConfig` to also remove `~/.alp/`):
```bash
# Via built-in CLI:
git alp uninstall

# One-line Linux / macOS:
curl -fsSL https://github.com/seyalco/Asset-Ledger-Protocol/releases/latest/download/uninstall.sh | bash

# Windows PowerShell (or double-click Uninstall-ALP.bat / Uninstall-ALP.command):
irm https://github.com/seyalco/Asset-Ledger-Protocol/releases/latest/download/install.ps1 -OutFile install.ps1; .\install.ps1 -Uninstall
```

### 2. Connect Cloud Storage in Seconds (`git alp auth`)

No manual `rclone` setup required—run the interactive onboarding wizard (similar to `gh auth login`):

```bash
git alp auth
```

Choose **Dropbox** (browser OAuth via `rclone authorize`), **S3-Compatible** (Cloudflare R2, AWS S3, MinIO), or an **existing `rclone` remote**. ALP automatically creates the remote, saves credentials outside Git (`~/.alp/config`, mode `0600`), and runs a **connection smoke test** to confirm upload/read/delete works.

```bash
git alp auth status
git alp auth logout
```

### 3. Initialize Your Project (Maintainers)

Inside your project repository root, run the interactive setup wizard:

```bash
git alp setup
```

This creates `.alpconfig` (commit this file to share `MAX_BACKUPS`, `ALLOWED_ACTORS`, and central `rclone` remotes with your team). To enable automated CI vaulting, copy [.github/workflows/alp-pipeline.yml](.github/workflows/alp-pipeline.yml) into your repository and configure your repository Secrets (`DROPBOX_TOKEN`, `S3_ACCESS_KEY`, `S3_SECRET_KEY`, `S3_ENDPOINT`).

### 4. Daily Workflow for Designers & Docs Authors

```bash
# Discover available assets (pipeable to grep)
git alp list | grep hero

# Download the raw editable file into Downloaded_Assets/ (SHA-256 verified)
git alp fetch hero

# After editing & exporting, hash + upload + append a new [VERSION: N] block
git alp push characters/hero.kra assets/textures/characters/hero.png

# Or quickly upload an image/media file and get a ready-to-paste Markdown tag:
git alp publish docs/diagram.png --name arch-diagram

# Commit the tiny .log file and open a Pull Request
git add design-log/characters/hero.kra.log
git commit -m "assets: refine hero shading (v2)"
```

### 4. Daily Workflow for Developers

Developers never need to download gigabytes of `.xcf`/`.kra` files—sync only lightweight exports in seconds:

```bash
# Check recent asset revisions and approvers
git alp status

# Bulk-sync all lightweight exported assets via rclone (with SHA-256 check)
git alp sync
```

---

## ALP Studio Web GUI (`git alp gui`)

Prefer a visual interface? Launch the zero-bloat, self-contained local web studio powered purely by Python 3's standard `http.server` (no Node.js, no external CDNs):

```bash
git alp gui
# Custom port / headless mode:
git alp gui --port 8765 --host 127.0.0.1 --no-browser
```

*(Convenience alias: `git alp --gui` routes directly to `git alp gui`.)*

### Studio Features
- **Asset Gallery & Explorer:** Browse `design-log/` cards with local export previews, version badges, author attribution, and instant search/folder/status filtering.
- **Ledger & X-Ray Inspector:** Inspect `[VERSION: N]` timelines, `SHA-256` checksums, raw/export URLs, and raw `.log` contents.
- **Live Audit Drawer:** See every underlying `git alp` command and real-time output executed under the hood.
- **One-Click Operations:** Fetch raw assets (with green `SHA-256` verification feedback), push new versions via file upload or workspace path, **Quick Publish Media** (drag-and-drop image upload returning a copyable `![name](url)` Markdown tag), sync all exports, run maintainer vault updates, and connect Dropbox/S3 storage via **Quick Storage Connect** in Dark/Light mode.

---

## Command Reference

| Command | Audience | Description |
| :--- | :--- | :--- |
| `git alp install` | Everyone | Install `git-alp` to system PATH and register global `git alp` alias. |
| `git alp uninstall` | Everyone | Remove installed `git-alp` binary, global `alias.alp`, desktop shortcuts (optional `--purge-config`). |
| `git alp auth [status\|logout]` | Everyone | Zero-friction storage onboarding wizard (Dropbox OAuth, S3/R2/MinIO, existing `rclone`) + smoke test. |
| `git alp setup` | Maintainers | Interactive wizard to create `.alpconfig` (`MAX_BACKUPS`, `ALLOWED_ACTORS`, remotes). |
| `git alp config --token` | Designers | Store personal upload credentials securely outside Git in `~/.alp/config` (`0600`). |
| `git alp push <raw> [export]` | Designers | Compute `SHA-256`, upload via `rclone`, prompt for `NOTE`, and record `[VERSION: N]`. |
| `git alp publish <file>` | Designers / Docs | Upload media/image to cloud/S3, log `SHA-256` in `design-log/`, and output `![name](url)` Markdown. |
| `git alp list` | Everyone | Display a `grep`-friendly table of all assets in `design-log/`. |
| `git alp status` | Everyone | Summarize latest versions, authors, approvers, checksums, and notes. |
| `git alp fetch <asset-name>` | Designers | Download raw editable asset to `Downloaded_Assets/` with path & `SHA-256` checks. |
| `git alp sync` | Developers | Recursively scan `design-log/` and bulk-download lightweight exports with `SHA-256` checks. |
| `git alp update <log-file>` | Maintainers | Manually verify temp links, rotate `tmp/` backups, vault to central storage, and update `.log`. |
| `git alp gui` | Everyone | Launch the local self-contained ALP Studio Web GUI (`--port`, `--host`, `--no-browser`). |

---

## Security Guarantees

- **Mandatory `SHA-256` Verification:** `fetch`, `sync`, `update`, and `alp-pipeline.yml` check every downloaded file against its ledger checksum and **immediately delete** any mismatched file.
- **Path Traversal Prevention:** Paths containing `..`, leading `/`, backslashes `\`, drive letters, or escaping symlinks are rejected before writing to disk.
- **Credential Isolation:** Personal tokens live strictly in `~/.alp/config` (`0600`); CI tokens live in GitHub Actions Secrets.
- **Actor Allowlisting:** `ALLOWED_ACTORS` in `.alpconfig` governs who may finalize central vault updates.

---

## Documentation & Examples

- **Protocol Specification:** [SPEC.md](SPEC.md)
- **Architecture & ADRs:** [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
- **Agent Guidelines:** [AGENTS.md](AGENTS.md)
- **CLI Implementation:** [bin/git-alp](bin/git-alp)
- **GitHub Actions Workflow:** [.github/workflows/alp-pipeline.yml](.github/workflows/alp-pipeline.yml)
- **Example Ledgers:** [examples/design-log/](examples/design-log/)
- **Test Suite:** [tests/test_git_alp.py](tests/test_git_alp.py)

---

## License

Licensed under the Apache License 2.0 — see [LICENSE.md](LICENSE.md) for details.
