# Asset Ledger Protocol (ALP) — Architecture & Decision Records

This document captures the design evolution, architectural trade-offs, and core rationale (**"the why"**) behind **Asset Ledger Protocol (`git-alp`)**. Future maintainers, contributors, and autonomous agents should read this alongside [SPEC.md](../SPEC.md) before altering core behaviors.

---

## 1. Origin & Evolution

ALP originated from a practical bottleneck encountered while authoring structured books and technical documentation in **ConTeXt** inside Git repositories:

1. **Text vs. Binary Asymmetry:** Source text, macros, and build scripts thrived in Git, while high-resolution `.xcf`, `.kra`, and `.blend` design assets immediately bloated repository history.
2. **Collaboration Friction:** Attempts to share binaries via ad-hoc cloud folders or GitHub Discussions either cluttered issue trackers, suffered from concurrency conflicts, or erased attribution when files were overwritten.
3. **Evolution to Ledgers (`design-log/`):** Instead of tracking binaries inside Git or building a custom binary-diff engine per authoring tool, the architecture converged on **mirrored plain-text ledgers** (`design-log/**/*.log`) paired with `rclone` cloud storage, automated SHA-256 verification, and a zero-dependency local Web Studio (`git alp gui`).

---

## 2. Architecture Decision Records (ADRs)

### ADR-01: Plain-Text Ledgers (`design-log/*.log`) over Binary Blobs & Databases

- **Context:** Tracking raw binary files directly in Git destroys clone performance; conversely, moving asset metadata into an external SQL/NoSQL database breaks offline Git history, requires hosting infrastructure, and introduces a single point of failure. Meanwhile, trying to parse/diff proprietary or complex binary internals (like GIMP `.xcf` undo stacks) couples the VCS to fragile application-specific APIs.
- **Decision:** Store all asset metadata, target paths, cryptographic checksums, and human-readable version history in structured, line-oriented plain-text `.log` files inside `design-log/`, mirroring the project's asset directory hierarchy.
- **Consequences:**
  - Git remains tiny (kilobytes) and natively provides `git log`, `git blame`, Pull Request reviews, and atomic branch merges over asset metadata.
  - Any developer, designer, or CI runner can inspect or audit asset history without specialized software or database access.
  - Ledgers follow a strict, deterministic schema defined in [SPEC.md](../SPEC.md).

---

### ADR-02: Hybrid Storage Strategy (Dropbox for Raw + S3 for Exports)

- **Context:** Raw editable source files (`.kra`, `.xcf`, `.psd`, `.blend`) are huge (often hundreds of megabytes) and fetched infrequently only by designers. Exported runtime/build artifacts (`.png`, `.webp`, `.fbx`) are small and synced frequently by every developer and CI build. Storing everything on S3 drives up egress bandwidth costs; storing everything on consumer cloud drives slows down bulk automated developer syncs.
- **Decision:** Adopt a storage-agnostic, **hybrid cloud architecture** powered by `rclone`:
  - **Raw Source Files (`RAW_URL`) $\rightarrow$ Dropbox** (or similar low/zero-egress storage familiar to non-technical designers).
  - **Exported Assets (`EXPORT_URL`) $\rightarrow$ S3-Compatible Storage** (AWS S3, Cloudflare R2, MinIO) for fast, parallelized bulk syncing via `git alp sync`.
- **Consequences:**
  - Egress costs remain near zero for independent creators and small studios.
  - Developers running `git alp sync` download only lightweight exports, never gigabytes of layered source files.
  - Because `rclone` abstracts storage backends, teams can switch or self-host remotes at any time without changing the ledger format.

---

### ADR-03: Two-Stage Link Lifecycle & Proof of Work

- **Context:** Requiring maintainers to manually upload files or trusting arbitrary external URLs submitted in Pull Requests introduces two severe problems: (1) temporary file-host links expire over time, breaking future downloads, and (2) malicious or compromised third-party links pose a supply-chain attack vector. Simultaneously, designers need permanent, public proof of their open-source contributions.
- **Decision:** Enforce a **Two-Stage Link Lifecycle**:
  1. **Stage 1 (Staging & Proof of Work):** `git alp push` computes `SHA-256` digests locally, uploads to the designer's personal remote (configured outside Git in `~/.alp/config`), and writes a `[VERSION: N]` block with the designer's `@handle`, `SHA-256`, and personal `RAW_URL` (`LAST_APPROVER: PENDING`). The designer commits this to a PR.
  2. **Stage 2 (Verification & Central Vaulting):** Upon merge to `main` (via `.github/workflows/alp-pipeline.yml` or manual `git alp update`), the pipeline checks `ALLOWED_ACTORS`, downloads from the staged URL, **strictly verifies `SHA-256`** (aborting immediately on mismatch), vaults the binaries to central Dropbox/S3 storage, replaces the temporary URLs in the latest version block with permanent vault URLs, updates `LAST_APPROVER`, and commits with `[skip ci]`.
- **Consequences:**
  - **Supply-Chain Integrity:** Every consumer (`fetch`, `sync`) and CI job validates `SHA-256` before accepting a file and deletes mismatched downloads immediately.
  - **Link Longevity:** Even if the designer's staging link expires hours later, central vaulting preserves the artifact.
  - **Immutable Designer Portfolio:** The designer's initial PR commit permanently preserves their GitHub identity, initial link, and `SHA-256` in Git history—provable Proof of Work even if central storage is later retired.

---

### ADR-04: Decoupled Storage & Safe Pruning

- **Context:** In Git LFS, pointer hashes are tightly coupled to server-side LFS object storage. Deleting old LFS objects to reclaim quota can break `git checkout` or `git lfs pull` on historical commits.
- **Decision:** Decouple Git ledger history from cloud object retention. During vault updates, previous central files are rotated into `tmp/` with a bounded retention count (`MAX_BACKUPS=3` by default), and maintainers are free to prune older cloud versions at any time.
- **Consequences:**
  - Git repositories never break if historical cloud files are archived or deleted.
  - Teams retain full control over storage budgets while keeping recent rollback capability in `tmp/`.

---

### ADR-05: Zero-Dependency CLI & Self-Contained Local Web GUI (`git alp gui`)

- **Context:** Designers are often deterred by terminal-only Git workflows, yet introducing heavy toolchains (Node.js, npm, React build pipelines, pip virtualenvs, or Docker containers) creates installation friction, security bloat, and cross-platform breakage.
- **Decision:** Implement the entire CLI (`bin/git-alp`) and the local **ALP Studio Web GUI** (`git alp gui` / `git alp --gui`) as a **single-file Python 3 script** using exclusively the Python standard library (`http.server.ThreadingHTTPServer`, `hashlib`, `pathlib`, `subprocess`, `json`, `urllib`, `webbrowser`) with embedded self-contained HTML/CSS/JS.
- **Consequences:**
  - Zero `pip install`, zero `npm install`, zero external CDNs, and zero Docker runtime required.
  - Runs identically on Linux, macOS, and Windows wherever Python 3, Git, and `rclone` exist.
  - Every Web GUI action calls the exact same security-hardened core functions as the CLI and logs every command transparently in the **Live Audit Drawer**.
  - Entire codebase can be audited in minutes.

---

## 3. Roadmap & Non-Goals

To keep ALP lightweight, reliable, and easy to adopt, several features are **explicitly out of scope (Non-Goals)**:

| Non-Goal | Rationale |
| :--- | :--- |
| **Central Database or Hosted SaaS Backend** | Reintroduces infrastructure cost, lock-in, and single points of failure. Git + `.log` files + `rclone` are sufficient. |
| **Mandatory Streaming or Social Gamification** | Early notes explored optional livestreams/process libraries; making them part of the core protocol adds social pressure and complexity unrelated to asset versioning. |
| **Application-Specific Binary Diffing (GIMP/Blender Plugins)** | Parsing internal layer trees breaks across software versions. External editor plugins may optionally wrap `git alp push`, but the core protocol remains format-agnostic. |
| **Containerized Hub Server / Remote Cloning UI** | Keeping `git alp gui` strictly scoped to the user's local repository eliminates remote-cloning attack surfaces and keeps the project pure and minimal. |
| **Storing Credentials Inside the Repository** | Secrets must never enter `.alpconfig` or `.log` files; personal tokens belong exclusively in `~/.alp/config` (`0600`), and CI secrets belong in GitHub Actions Secrets. |
