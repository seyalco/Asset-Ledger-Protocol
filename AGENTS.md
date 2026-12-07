# Agent & Contributor Guidelines (`AGENTS.md`)

**STOP AND READ FIRST:** Before modifying any code, configuration, or specification in this repository, you MUST read:
1. [SPEC.md](SPEC.md) — Canonical `.log` file schema, link lifecycle, and security requirements.
2. [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) — Architecture Decision Records (ADRs) and explicit Non-Goals.

---

## Non-Negotiable Project Red Lines

1. **Zero External Dependencies:**
   - `bin/git-alp` and `tests/test_git_alp.py` MUST use **Python 3 standard library only** (`pip` packages are forbidden).
   - The embedded Web Studio (`ALP_STUDIO_HTML` inside `bin/git-alp`) MUST remain a self-contained single-page app with **no Node.js, no bundlers, and no external CDN scripts/fonts**.
   - Keep `bin/git-alp` portable as a single executable file so `./bin/git-alp install` works standalone.
   - Do NOT reintroduce Docker files (`Dockerfile`, `docker-compose.yml`) or remote GitHub-cloning Hub modes.

2. **Mandatory Security Controls:**
   - **SHA-256 Verification & Purge-on-Mismatch:** Every download path (`fetch`, `sync`, `update`, GUI endpoints, and `.github/workflows/alp-pipeline.yml`) MUST verify `SHA-256` against the ledger and **immediately delete** any mismatched file.
   - **Path Traversal Prevention:** Always validate relative paths (`TARGET_RAW_PATH`, `TARGET_EXPORT_PATH`, `DESIGN_LOG_DIR`, GUI inputs) through `validate_safe_rel_path` to block `..`, absolute paths, backslashes, drive prefixes, and escaping symlinks.
   - **Credential Isolation:** Never store tokens or secrets inside `.alpconfig` or `design-log/`. Personal credentials belong strictly in `~/.alp/config` (`0700` directory, `0600` file mode) or `rclone`'s user config (managed via `git alp auth`), and secrets must always be masked in CLI/API outputs.
   - **No Shell Injection:** Always invoke `git` and `rclone` with argument lists (`shell=False`).
   - **Zero-Friction Guidance:** If `push`, `publish`, or `sync` fails due to unconfigured storage, preserve clear guidance directing users/agents to `git alp auth` (and interactive prompt fallback on TTY).

3. **`.log` Format & Pipeline Compatibility:**
   - Preserve exact header keys (`TARGET_RAW_PATH`, `TARGET_EXPORT_PATH`, `LAST_APPROVER`) and reverse-chronological `[VERSION: N]` fields (`DATE`, `AUTHOR`, `RAW_SHA256`, `EXPORT_SHA256`, `RAW_URL`, `EXPORT_URL`, `NOTE`).
   - Any ledger format change must remain synchronized across `SPEC.md`, `bin/git-alp`, `.github/workflows/alp-pipeline.yml`, and `examples/design-log/`.

4. **Verification Gate:**
   - After any code edit, run the full test suite and ensure all tests pass:
     ```bash
     python3 -m unittest tests/test_git_alp.py -v
     ```
   - Clean up temporary `__pycache__/` directories before committing.

5. **Automated Releases (`v*` Tags):**
   - `.github/workflows/release.yml` automatically runs the full test suite, builds `dist-release/` packages (`git-alp`, `install.sh`, `uninstall.sh`, `install.ps1`, `ALP-Desktop-Windows.zip`, `ALP-Desktop-Unix.tar.gz`, `SHA256SUMS.txt`), and publishes the GitHub Release whenever a `v*` tag is pushed.
   - To ship a new release: update `VERSION` in `bin/git-alp`, verify all tests pass, commit/push to `main`, and push a new annotated `v*` tag (`git tag -a vX.Y.Z -m "..." && git push origin vX.Y.Z`).
