#!/usr/bin/env python3
"""Comprehensive end-to-end tests for Asset Ledger Protocol (git-alp)."""

from __future__ import annotations

import hashlib
import os
import stat
import subprocess
import tempfile
import time
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
GIT_ALP_BIN = REPO_ROOT / "bin" / "git-alp"
EXAMPLES_LOG_DIR = REPO_ROOT / "examples" / "design-log"


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest().lower()


class GitAlpTestSuite(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory(prefix="alp_test_")
        self.root = Path(self.tmp.name)
        self.proj = self.root / "project"
        self.proj.mkdir()
        self.alp_home = self.root / "alp_home"
        self.global_gitconfig = self.root / "gitconfig"
        self.personal_remote = self.root / "personal_cloud"
        self.central_raw = self.root / "central_dropbox"
        self.central_export = self.root / "central_s3"
        for d in (self.personal_remote, self.central_raw, self.central_export):
            d.mkdir()

        self.env = os.environ.copy()
        self.env["ALP_HOME"] = str(self.alp_home)
        self.env["GIT_CONFIG_GLOBAL"] = str(self.global_gitconfig)
        self.env["GIT_AUTHOR_NAME"] = "Sara Designer"
        self.env["GIT_AUTHOR_EMAIL"] = "sara@example.com"
        self.env["GIT_COMMITTER_NAME"] = "Sara Designer"
        self.env["GIT_COMMITTER_EMAIL"] = "sara@example.com"

        subprocess.run(["git", "init"], cwd=self.proj, env=self.env, check=True, capture_output=True)
        subprocess.run(
            ["git", "config", "user.name", "Sara Designer"],
            cwd=self.proj, env=self.env, check=True, capture_output=True,
        )
        subprocess.run(
            ["git", "config", "user.email", "sara@example.com"],
            cwd=self.proj, env=self.env, check=True, capture_output=True,
        )

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def run_alp(
        self,
        args: list[str],
        cwd: Path | None = None,
        stdin_text: str | None = None,
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["python3", str(GIT_ALP_BIN), *args],
            cwd=str(cwd or self.proj),
            env=self.env,
            input=stdin_text,
            capture_output=True,
            text=True,
            check=False,
        )

    def test_install_and_git_alias(self) -> None:
        prefix = self.root / "local_bin"
        res = self.run_alp(["install", "--prefix", str(prefix)])
        self.assertEqual(res.returncode, 0, res.stderr)
        installed = prefix / "git-alp"
        self.assertTrue(installed.is_file())
        self.assertTrue(os.access(installed, os.X_OK))

        # Invoke via real `git alp --version` using isolated GIT_CONFIG_GLOBAL
        git_res = subprocess.run(
            ["git", "alp", "--version"],
            cwd=str(self.proj),
            env=self.env,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(git_res.returncode, 0, git_res.stderr)
        self.assertIn("git-alp", git_res.stdout)

    def test_setup_interactive_and_config_token(self) -> None:
        # Interactive setup wizard
        wizard_input = "\n".join([
            "design-log",
            "3",
            "github-actions[bot],@maintainer",
            str(self.central_raw),
            str(self.central_export),
            str(self.personal_remote),
        ]) + "\n"
        res = self.run_alp(["setup"], stdin_text=wizard_input)
        self.assertEqual(res.returncode, 0, res.stderr)
        cfg_text = (self.proj / ".alpconfig").read_text(encoding="utf-8")
        self.assertIn("MAX_BACKUPS=3", cfg_text)
        self.assertIn("ALLOWED_ACTORS=github-actions[bot],@maintainer", cfg_text)
        self.assertTrue((self.proj / "design-log").is_dir())

        # Personal token stored outside Git with strict permissions
        cfg_res = self.run_alp([
            "config",
            "--token", "super_secret_token_1234",
            "--remote", str(self.personal_remote),
            "--github-user", "sara-designer",
        ])
        self.assertEqual(cfg_res.returncode, 0, cfg_res.stderr)
        user_cfg_file = self.alp_home / "config"
        self.assertTrue(user_cfg_file.is_file())
        mode = stat.S_IMODE(user_cfg_file.stat().st_mode)
        self.assertEqual(mode, 0o600)
        self.assertFalse((self.proj / ".alp").exists())

        show_res = self.run_alp(["config", "--show"])
        self.assertEqual(show_res.returncode, 0, show_res.stderr)
        self.assertNotIn("super_secret_token_1234", show_res.stdout)
        self.assertIn("1234", show_res.stdout)
        self.assertIn("@sara-designer", show_res.stdout)

    def test_examples_list_and_status(self) -> None:
        # Copy example design-log into temp project and test list/status
        dst = self.proj / "design-log"
        dst.mkdir()
        for src in EXAMPLES_LOG_DIR.rglob("*.log"):
            rel = src.relative_to(EXAMPLES_LOG_DIR)
            (dst / rel).parent.mkdir(parents=True, exist_ok=True)
            (dst / rel).write_text(src.read_text(encoding="utf-8"), encoding="utf-8")

        list_res = self.run_alp(["list"])
        self.assertEqual(list_res.returncode, 0, list_res.stderr)
        self.assertIn("characters/hero.kra", list_res.stdout)
        self.assertIn("ui/main-menu-bg.xcf", list_res.stdout)
        self.assertIn("v2", list_res.stdout)

        status_res = self.run_alp(["status"])
        self.assertEqual(status_res.returncode, 0, status_res.stderr)
        self.assertIn("@sara-designer", status_res.stdout)
        self.assertIn("@art-director", status_res.stdout)

    def test_full_lifecycle_push_fetch_sync_update_and_security(self) -> None:
        # 1. Setup & config
        res = self.run_alp([
            "setup", "--non-interactive",
            "--max-backups", "3",
            "--allowed-actors", "github-actions[bot],@art-director",
            "--raw-remote", str(self.central_raw),
            "--export-remote", str(self.central_export),
            "--personal-remote", str(self.personal_remote),
        ])
        self.assertEqual(res.returncode, 0, res.stderr)
        self.run_alp([
            "config",
            "--remote", str(self.personal_remote),
            "--github-user", "@sara-designer",
        ])

        # 2. Push v1 & v2
        raw_src = self.proj / "characters" / "hero.kra"
        exp_src = self.proj / "assets" / "hero.png"
        raw_src.parent.mkdir(parents=True)
        exp_src.parent.mkdir(parents=True)

        raw_v1 = b"RAW_KRA_V1_DATA"
        exp_v1 = b"PNG_EXPORT_V1_DATA"
        raw_src.write_bytes(raw_v1)
        exp_src.write_bytes(exp_v1)

        p1 = self.run_alp(["push", str(raw_src), str(exp_src)], stdin_text="Initial hero upload\n")
        self.assertEqual(p1.returncode, 0, p1.stderr)

        log_file = self.proj / "design-log" / "characters" / "hero.kra.log"
        self.assertTrue(log_file.is_file())
        log_text = log_file.read_text(encoding="utf-8")
        self.assertIn("[VERSION: 1]", log_text)
        self.assertIn(sha256_bytes(raw_v1), log_text)
        self.assertIn(sha256_bytes(exp_v1), log_text)
        self.assertIn("LAST_APPROVER: PENDING", log_text)

        # Remove local copies before testing fetch/sync
        raw_src.unlink()
        exp_src.unlink()

        # 3. Test unauthorized update fails
        bad_upd = self.run_alp(["update", str(log_file), "--actor", "@random-user"])
        self.assertNotEqual(bad_upd.returncode, 0)
        self.assertIn("Unauthorized actor", bad_upd.stderr)

        # 4. Authorized update vaults to central_raw & central_export and replaces URLs
        upd = self.run_alp(["update", str(log_file), "--actor", "@art-director"])
        self.assertEqual(upd.returncode, 0, upd.stderr)
        updated_text = log_file.read_text(encoding="utf-8")
        self.assertIn("LAST_APPROVER: @art-director", updated_text)
        self.assertIn(str(self.central_raw), updated_text)
        self.assertIn(str(self.central_export), updated_text)
        self.assertNotIn(str(self.personal_remote), updated_text)

        # 5. Test fetch downloads to Downloaded_Assets/ and validates SHA-256
        f_res = self.run_alp(["fetch", "hero"])
        self.assertEqual(f_res.returncode, 0, f_res.stderr)
        fetched_file = self.proj / "Downloaded_Assets" / "characters" / "hero.kra"
        self.assertTrue(fetched_file.is_file())
        self.assertEqual(fetched_file.read_bytes(), raw_v1)

        # 6. Test sync downloads lightweight export to TARGET_EXPORT_PATH and validates SHA-256
        s_res = self.run_alp(["sync"])
        self.assertEqual(s_res.returncode, 0, s_res.stderr)
        self.assertTrue(exp_src.is_file())
        self.assertEqual(exp_src.read_bytes(), exp_v1)

        # Second sync is up-to-date skip
        s_res2 = self.run_alp(["sync"])
        self.assertEqual(s_res2.returncode, 0, s_res2.stderr)
        self.assertIn("[UP-TO-DATE]", s_res2.stdout)

        # 7. Test 3-backup rotation in tmp/ across 5 updates
        for ver in range(2, 6):
            time.sleep(1.05)  # ensure distinct UTC second timestamps in backup names
            raw_bytes = f"RAW_KRA_V{ver}".encode()
            exp_bytes = f"PNG_V{ver}".encode()
            raw_src.write_bytes(raw_bytes)
            exp_src.write_bytes(exp_bytes)
            pr = self.run_alp(["push", str(raw_src), str(exp_src), "-m", f"Version {ver}"])
            self.assertEqual(pr.returncode, 0, pr.stderr)
            ur = self.run_alp(["update", str(log_file), "--actor", "@art-director"])
            self.assertEqual(ur.returncode, 0, ur.stderr)

        tmp_raw_backups = list((self.central_raw / "tmp" / "characters").glob("hero.kra.*"))
        self.assertEqual(len(tmp_raw_backups), 3, f"Expected 3 backups, got: {tmp_raw_backups}")

        # 8. Security Test: SHA-256 mismatch deletes file immediately on fetch & sync
        fetched_file.unlink()
        central_raw_file = self.central_raw / "characters" / "hero.kra"
        central_raw_file.write_bytes(b"TAMPERED_MALICIOUS_PAYLOAD")
        bad_fetch = self.run_alp(["fetch", "hero"])
        self.assertNotEqual(bad_fetch.returncode, 0)
        self.assertIn("SHA-256 mismatch", bad_fetch.stderr)
        self.assertFalse(fetched_file.exists(), "Tampered file must be deleted immediately!")

        exp_src.unlink()
        central_exp_file = self.central_export / "assets" / "hero.png"
        central_exp_file.write_bytes(b"TAMPERED_EXPORT")
        bad_sync = self.run_alp(["sync"])
        self.assertNotEqual(bad_sync.returncode, 0)
        self.assertIn("SHA-256 mismatch", bad_sync.stderr)
        self.assertFalse(exp_src.exists(), "Tampered synced export must be deleted immediately!")

        # 9. Security Test: Path traversal blocked in fetch and sync
        evil_log = self.proj / "design-log" / "evil.log"
        evil_log.write_text(
            "# ASSET LEDGER PROTOCOL (ALP) - ASSET LOG\n"
            "TARGET_RAW_PATH: ../../escaped.kra\n"
            "TARGET_EXPORT_PATH: ../escaped.png\n"
            "LAST_APPROVER: @bad\n\n"
            "[VERSION: 1]\n"
            "DATE: 2026-12-07 00:00:00 UTC\n"
            "AUTHOR: @bad\n"
            f"RAW_SHA256: {sha256_bytes(b'x')}\n"
            f"EXPORT_SHA256: {sha256_bytes(b'x')}\n"
            f"RAW_URL: {central_raw_file.as_uri()}\n"
            f"EXPORT_URL: {central_exp_file.as_uri()}\n"
            "NOTE: traversal test\n",
            encoding="utf-8",
        )
        evil_fetch = self.run_alp(["fetch", "evil"])
        self.assertNotEqual(evil_fetch.returncode, 0)
        self.assertIn("path traversal", evil_fetch.stderr.lower())
        self.assertFalse((self.proj / "escaped.kra").exists())

        evil_sync = self.run_alp(["sync"])
        self.assertNotEqual(evil_sync.returncode, 0)
        self.assertFalse((self.proj.parent / "escaped.png").exists())


if __name__ == "__main__":
    unittest.main(verbosity=2)
