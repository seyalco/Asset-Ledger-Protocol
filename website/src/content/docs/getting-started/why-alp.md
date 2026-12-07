---
title: Why ALP? Architecture & Philosophy
description: The origin story from ConTeXt publishing and the Architecture Decision Records behind Asset Ledger Protocol.
---

## Origin Story: Born from ConTeXt & Open-Source Design

Asset Ledger Protocol began with a real-world workflow frustration while authoring books and structured technical documents in **ConTeXt** inside Git repositories.

Text manuscripts, typesetting macros, and code lived effortlessly in Git. Yet the moment layered artwork (`.xcf`, `.kra`, `.blend`, `.psd`) entered the repository, collaboration broke down:

1. **Git bloats on binary blobs:** Every minor color adjustment forced Git to store another multi-hundred-megabyte snapshot.
2. **Coders and designers collide:** Developers only need lightweight exported `.png` or `.fbx` files to compile—never 500 MB source files.
3. **Designers lose Proof of Work:** Unlike developers whose commits appear on their public GitHub profile, designers' contributions were routinely overwritten in shared folders or lost in chat threads.

ALP resolves all three problems by turning `design-log/**/*.log` into **cryptographically verified plain-text ledgers**.

---

## Two-Stage Link Lifecycle

```mermaid
flowchart LR
    D["Designer Local Edit"] -->|"git alp push (SHA-256 + personal upload)"| P["PR on GitHub (design-log/*.log)"]
    P -->|"Proof of Work preserved in Git history"| M["Merge to main"]
    M -->|"alp-pipeline.yml or git alp update"| V["Verify SHA-256 & Abort on Mismatch"]
    V -->|"Rotate <= MAX_BACKUPS"| B["tmp/ Backups"]
    V -->|"Raw Source"| DB["Central Dropbox"]
    V -->|"Lightweight Export"| S3["Central S3"]
    DB --> L["Replace temp URL with permanent vault URL"]
    S3 --> L
    L -->|"Commit [skip ci]"| R["Updated .log in Git"]
```

---

## Hybrid Storage & Consumer Flow

```mermaid
flowchart TD
    LOG["design-log/characters/hero.kra.log"] -->|"git alp fetch hero"| RAW["Dropbox Raw Storage"]
    RAW -->|"Verify RAW_SHA256"| DA["Downloaded_Assets/characters/hero.kra"]
    LOG -->|"git alp sync"| EXP["S3 Export Storage"]
    EXP -->|"Verify EXPORT_SHA256"| DEV["assets/textures/characters/hero.png"]
```

---

## Core Architecture Decisions (ADRs)

1. **ADR-01 — Plain-Text Ledgers over Binary Blobs & Databases:** Every asset has a single `.log` file mirroring its project path inside `design-log/`. No external database is required; Git natively provides `blame`, `log`, and PR review.
2. **ADR-02 — Hybrid Cloud Storage:** Heavy raw source files live on Dropbox (generous free egress for occasional designer fetches); lightweight exports live on S3-compatible storage (fast bulk `rclone` syncs for developers).
3. **ADR-03 — Two-Stage Link Lifecycle & Proof of Work:** Designers stage via personal links (`PENDING`), preserving their GitHub identity and `SHA-256` forever in Git history, while CI vaults verified binaries to central storage so links never expire.
4. **ADR-04 — Decoupled Storage & Safe Pruning:** Unlike Git LFS, deleting old binary versions from cloud storage (with bounded `tmp/` backup rotation) never breaks `git checkout` or historical commits.
5. **ADR-05 — Zero-Dependency CLI & Self-Contained Web GUI:** Pure Python 3 standard library ensures effortless cross-platform auditing and single-file installation without Node.js or Docker.

Read the full specification in [docs/ARCHITECTURE.md](https://github.com/seyalco/Asset-Ledger-Protocol/blob/main/docs/ARCHITECTURE.md).
