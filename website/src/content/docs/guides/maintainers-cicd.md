---
title: "Maintainer & CI/CD Guide"
description: Configure Dropbox + S3 with rclone, set up alp-pipeline.yml for automated vaulting, and run manual updates.
---

Maintainers control central cloud storage, authorized approvers (`ALLOWED_ACTORS`), and retention budgets without risking repository breakage.

---

## 1. Configure Central Storage Remotes (`rclone`)

ALP uses a **hybrid cloud** model:
- **`RAW_REMOTE` (Dropbox):** Stores large raw editable source files (`.kra`, `.xcf`, `.blend`).
- **`EXPORT_REMOTE` (S3-Compatible Storage):** Stores lightweight exported files (`.png`, `.fbx`) on AWS S3, Cloudflare R2, or MinIO.

Configure both remotes locally with `rclone config`, or provide their credentials via GitHub Actions Secrets.

---

## 2. Automated Vaulting with GitHub Actions (`alp-pipeline.yml`)

Copy [.github/workflows/alp-pipeline.yml](https://github.com/seyalco/Asset-Ledger-Protocol/blob/main/.github/workflows/alp-pipeline.yml) into your repository's `.github/workflows/` directory.

### Required Repository Secrets

| Secret Name | Purpose |
| :--- | :--- |
| `DROPBOX_TOKEN` | Dropbox OAuth bearer access token for uploading raw files and creating direct links. |
| `S3_ACCESS_KEY` | Access key ID for your S3-compatible bucket. |
| `S3_SECRET_KEY` | Secret access key for your S3-compatible bucket. |
| `S3_ENDPOINT` | S3 endpoint URL (e.g. `s3.us-east-1.amazonaws.com` or Cloudflare R2 endpoint). |
| `S3_REGION` | *(Optional)* S3 region name. |
| `PAT_TOKEN` | *(Optional)* Personal Access Token if branch protection requires bypassing `GITHUB_TOKEN` to push `[skip ci]` commits. |

### What `alp-pipeline.yml` Does on Merge to `main` / `master`

1. Detects modified `design-log/**/*.log` files (skipping commits tagged `[skip ci]`).
2. Checks actor authorization against `ALLOWED_ACTORS` in `.alpconfig`.
3. Downloads the temporary `RAW_URL` (and `EXPORT_URL` if present) and **verifies `SHA-256`**—aborting immediately on mismatch.
4. **Backup Rotation (`tmp/`):** Copies the previous central file into `<remote>/tmp/<path>.<UTC-timestamp>` and retains at most `MAX_BACKUPS` (default `3`) backups.
5. Uploads the raw asset to Dropbox and the exported asset to S3.
6. Replaces temporary URLs in the latest `[VERSION: N]` block with permanent central URLs, updates `LAST_APPROVER`, and commits with `[skip ci]`.

---

## 3. Manual Vaulting for Small Teams (`git alp update`)

Teams without GitHub Actions can run the exact same verification, `tmp/` backup rotation, and central upload pipeline manually from a maintainer's machine:

```bash
git alp update design-log/characters/hero.kra.log --actor @art-director
```

Then review and commit the updated `.log` file:

```bash
git add design-log/characters/hero.kra.log
git commit -m "chore(alp): vault hero.kra v2 [skip ci]"
```
