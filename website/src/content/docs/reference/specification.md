---
title: Protocol Specification (.log)
description: Canonical .log file format, directory mapping rules, and configuration schemas for Asset Ledger Protocol.
---

## 1. Directory Mapping (`design-log/`)

Every tracked binary asset has exactly one UTF-8 `.log` ledger inside `design-log/`, mirroring its relative `TARGET_RAW_PATH` with `.log` appended:

```text
<project-root>/
├── .alpconfig
├── design-log/
│   ├── characters/
│   │   └── hero.kra.log        # Mirrors characters/hero.kra
│   └── ui/
│       └── main-menu-bg.xcf.log
├── Downloaded_Assets/          # Gitignored local workspace for `fetch`
└── assets/                     # Local runtime targets for `sync`
```

---

## 2. Canonical `.log` Format

Each `.log` file consists of a fixed **Asset Identity Header** followed by reverse-chronological `[VERSION: N]` blocks (newest version first):

```text
# ==============================================================================
# ASSET LEDGER PROTOCOL (ALP) - ASSET LOG
# ==============================================================================
TARGET_RAW_PATH: characters/hero.kra
TARGET_EXPORT_PATH: assets/textures/characters/hero.png
LAST_APPROVER: @art-director

# ==============================================================================
# VERSION HISTORY
# ==============================================================================

[VERSION: 2]
DATE: 2026-12-07 06:00:00 UTC
AUTHOR: @sara-designer (Sara Ahmadi)
RAW_SHA256: 4fc9b3294711fdb8530a1470559bc8bc8f7c166d48225e3648cf498bc535e69e
EXPORT_SHA256: 2c26b46b68ffc68ff99b453c1d30413413422d706483bfa0f98a5e886266e7ae
RAW_URL: https://www.dropbox.com/scl/fi/example-hero-v2/hero.kra?dl=1
EXPORT_URL: s3:forgeyard-assets/exported/assets/textures/characters/hero.png
NOTE: Adjusted warm color grading and refined armor highlights.

[VERSION: 1]
DATE: 2026-12-01 10:15:00 UTC
AUTHOR: @ali-art (Ali Rezaei)
RAW_SHA256: 9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08
EXPORT_SHA256: NONE
RAW_URL: https://www.dropbox.com/scl/fi/example-hero-v1/hero.kra?dl=1
EXPORT_URL: NONE
NOTE: Initial base character sketch and layer structure.
```

---

## 3. Field Definitions

### Header Fields

| Field | Required | Description |
| :--- | :---: | :--- |
| `TARGET_RAW_PATH` | Yes | Relative POSIX path where raw editable files are placed under `Downloaded_Assets/`. |
| `TARGET_EXPORT_PATH` | Yes | Relative POSIX path in project root for `git alp sync`, or `NONE`. |
| `LAST_APPROVER` | Yes | `@handle` or `github-actions[bot]` that verified and vaulted the latest version, or `PENDING`. |

### Version Block Fields (`[VERSION: N]`)

| Field | Required | Description |
| :--- | :---: | :--- |
| `DATE` | Yes | UTC timestamp formatted as `YYYY-MM-DD HH:MM:SS UTC`. |
| `AUTHOR` | Yes | Contributor identity (e.g. `@github-handle (Display Name)`). |
| `RAW_SHA256` | Yes | 64-character lowercase hexadecimal `SHA-256` digest of the raw file. |
| `EXPORT_SHA256` | Yes | 64-character lowercase hexadecimal `SHA-256` digest of the export file, or `NONE`. |
| `RAW_URL` | Yes | Direct HTTP(S) URL, `file://` URI, or `rclone` remote URI for the raw file. |
| `EXPORT_URL` | Yes | Direct URL or `rclone` remote URI (`s3:bucket/...`) for the export file, or `NONE`. |
| `NOTE` | Yes | Single-line summary of the revision. |

For complete normative rules, see [SPEC.md](https://github.com/seyalco/Asset-Ledger-Protocol/blob/main/SPEC.md).
