---
title: "Designer's Guide"
description: Step-by-step workflow for designers using ALP Studio Web GUI, fetch, push, and building verifiable Proof of Work.
---

ALP lets designers work in Krita, GIMP, Blender, or Photoshop without wrestling with Git LFS or filling up repositories—while earning **official GitHub contribution commits** for every merged asset update.

---

## Option A: Visual Workflow (`git alp gui`)

Launch the built-in local studio from your project root:

```bash
git alp gui
```

1. **Browse & Inspect:** Filter cards in the **Asset Gallery** by folder, author, or approval status, and click **X-Ray Inspect** to view every historical `[VERSION: N]` note and checksum.
2. **Fetch the Latest Raw File:** Click **Fetch Raw**. ALP downloads the raw editable file into `Downloaded_Assets/` and shows a green **SHA-256 Verified** confirmation banner.
3. **Edit & Export:** Modify the file in your design tool and export your lightweight preview/build file (for example, `.png`).
4. **Push New Version:** Click **+ Push Version**, select your raw file (and optional export file), write a concise `NOTE`, and click **Compute SHA-256 & Push Version**. Watch the **Live Audit Drawer** at the bottom to see the exact `git alp push` execution.
5. **Quick Publish Media:** Need an image URL for docs or Markdown? Click **+ Publish Media**, drag-and-drop your image, and copy the generated `![name](direct_url)` snippet.
6. **Open a Pull Request:** Commit the updated `.log` file under `design-log/` and open a PR on GitHub.

---

## Option B: Terminal Workflow (`fetch` & `push`)

### 1. Discover and Fetch an Asset

```bash
# Search available assets
git alp list | grep hero

# Download raw file into Downloaded_Assets/ (SHA-256 verified)
git alp fetch hero
```

Need to inspect or recover an older revision? Pass `--version`:

```bash
git alp fetch hero --version 1
```

### 2. Push Your Changes

```bash
git alp push characters/hero.kra assets/textures/characters/hero.png -m "Refined warm rim lighting"
```

What happens automatically:
- Computes `RAW_SHA256` and `EXPORT_SHA256`.
- Uploads to your personal staging remote using credentials from `~/.alp/config`.
- Inserts a new `[VERSION: N]` block at the top of `design-log/characters/hero.kra.log` with your `@handle` and UTC timestamp.

### 3. Quick Media Publish (`publish`)

Publishing an image or diagram directly for Markdown, `README.md`, or Astro docs:

```bash
git alp publish docs/diagram.png --name arch-diagram --note "Protocol flow diagram"
```

ALP uploads the file, records its `SHA-256` inside `design-log/media/arch-diagram.png.log`, and prints both the Direct URL and ready-to-paste `![arch-diagram](...)` Markdown tag.

### 4. Commit & Earn Proof of Work

```bash
git add design-log/characters/hero.kra.log
git commit -m "assets: refine hero rim lighting (v2)"
git push
```

Once your Pull Request is merged, your GitHub username, initial upload link, and cryptographic `SHA-256` remain permanently verifiable in Git history as **Proof of Work** for your portfolio.
