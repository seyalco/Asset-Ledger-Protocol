#!/usr/bin/env python3
"""Comprehensive end-to-end tests for Asset Ledger Protocol (git-alp)."""

from __future__ import annotations

import base64
import hashlib
import importlib.machinery
import importlib.util
import json
import os
import stat
import subprocess
import sys
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.request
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
        self.rclone_conf = self.root / "rclone.conf"
        self.global_gitconfig = self.root / "gitconfig"
        self.personal_remote = self.root / "personal_cloud"
        self.central_raw = self.root / "central_dropbox"
        self.central_export = self.root / "central_s3"
        for d in (self.personal_remote, self.central_raw, self.central_export):
            d.mkdir()

        self.env = os.environ.copy()
        self.env["ALP_HOME"] = str(self.alp_home)
        self.env["RCLONE_CONFIG"] = str(self.rclone_conf)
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
            input=stdin_text if stdin_text is not None else "",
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

        # Create dummy config and verify `git alp uninstall --prefix ... --purge-config`
        self.run_alp(["config", "--github-user", "@sara"])
        self.assertTrue((self.alp_home / "config").is_file())
        un_res = self.run_alp(["uninstall", "--prefix", str(prefix), "--purge-config"])
        self.assertEqual(un_res.returncode, 0, un_res.stderr)
        self.assertFalse(installed.exists())
        self.assertFalse(self.alp_home.exists())

        alias_after = subprocess.run(
            ["git", "config", "--global", "--get-all", "alias.alp"],
            env=self.env, capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(alias_after.returncode, 0)

    def test_unix_installer_and_uninstaller_scripts(self) -> None:
        fake_home = self.root / "fake_home"
        (fake_home / "Desktop").mkdir(parents=True)
        bundle = self.root / "bundle"
        bundle.mkdir()
        shutil_src = GIT_ALP_BIN.read_bytes()
        (bundle / "git-alp").write_bytes(shutil_src)
        (bundle / "install.sh").write_text(
            (REPO_ROOT / "installers" / "install.sh").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        (bundle / "uninstall.sh").write_text(
            (REPO_ROOT / "installers" / "uninstall.sh").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        # First test tampered SHA256SUMS.txt rejection
        (bundle / "SHA256SUMS.txt").write_text(("0" * 64) + "  git-alp\n", encoding="utf-8")
        env = self.env.copy()
        env["HOME"] = str(fake_home)
        env["ALP_HOME"] = str(fake_home / ".alp")
        env["ALP_INSTALL_DIR"] = str(fake_home / ".local" / "bin")
        bad_inst = subprocess.run(
            ["bash", str(bundle / "install.sh"), "--desktop"],
            env=env, capture_output=True, text=True, check=False,
        )
        self.assertNotEqual(bad_inst.returncode, 0)
        self.assertIn("SHA-256 mismatch", bad_inst.stderr)
        self.assertFalse((fake_home / ".local" / "bin" / "git-alp").exists())

        # Now test valid SHA256SUMS.txt install + desktop shortcut + uninstall.sh
        (bundle / "SHA256SUMS.txt").write_text(f"{sha256_bytes(shutil_src)}  git-alp\n", encoding="utf-8")
        ok_inst = subprocess.run(
            ["bash", str(bundle / "install.sh"), "--desktop"],
            env=env, capture_output=True, text=True, check=False,
        )
        self.assertEqual(ok_inst.returncode, 0, ok_inst.stderr)
        self.assertTrue((fake_home / ".local" / "bin" / "git-alp").is_file())
        self.assertTrue((fake_home / ".bashrc").is_file())
        self.assertIn(".local/bin", (fake_home / ".bashrc").read_text(encoding="utf-8"))
        self.assertTrue((fake_home / ".local" / "share" / "applications" / "alp-studio.desktop").is_file())

        ok_un = subprocess.run(
            ["bash", str(bundle / "uninstall.sh"), "--purge-config"],
            env=env, capture_output=True, text=True, check=False,
        )
        self.assertEqual(ok_un.returncode, 0, ok_un.stderr)
        self.assertFalse((fake_home / ".local" / "bin" / "git-alp").exists())
        self.assertFalse((fake_home / ".local" / "share" / "applications" / "alp-studio.desktop").exists())
        self.assertFalse((fake_home / "Desktop" / "ALP Studio.desktop").exists())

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

    def test_gui_server_apis_and_security(self) -> None:
        # 1. Verify hidden `--gui` convenience alias routes to `gui` subcommand
        alias_help = self.run_alp(["--gui", "--help"])
        self.assertEqual(alias_help.returncode, 0, alias_help.stderr)
        self.assertIn("--no-browser", alias_help.stdout)
        self.assertNotIn("--hub", alias_help.stdout)

        # 2. Load git-alp module cleanly & start local Web GUI server on ephemeral port
        loader = importlib.machinery.SourceFileLoader("git_alp_mod", str(GIT_ALP_BIN))
        spec = importlib.util.spec_from_loader("git_alp_mod", loader)
        assert spec is not None and spec.loader is not None
        mod = importlib.util.module_from_spec(spec)
        sys.modules["git_alp_mod"] = mod
        spec.loader.exec_module(mod)

        old_alp_home = os.environ.get("ALP_HOME")
        old_rclone_cfg = os.environ.get("RCLONE_CONFIG")
        os.environ["ALP_HOME"] = str(self.alp_home)
        os.environ["RCLONE_CONFIG"] = str(self.rclone_conf)
        server, _state = mod.start_gui_server(self.proj, host="127.0.0.1", port=0)
        port = server.server_address[1]
        base_url = f"http://127.0.0.1:{port}"
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()

        def http_json(path: str, method: str = "GET", payload: dict | None = None) -> tuple[int, dict]:
            data = json.dumps(payload).encode("utf-8") if payload is not None else None
            headers = {"Content-Type": "application/json"} if data is not None else {}
            req = urllib.request.Request(f"{base_url}{path}", data=data, headers=headers, method=method)
            try:
                with urllib.request.urlopen(req, timeout=10) as resp:
                    return resp.status, json.loads(resp.read().decode("utf-8"))
            except urllib.error.HTTPError as err:
                with err:
                    return err.code, json.loads(err.read().decode("utf-8"))

        try:
            # 3. GET / serves self-contained HTML with security headers
            with urllib.request.urlopen(f"{base_url}/", timeout=10) as resp:
                self.assertEqual(resp.status, 200)
                self.assertEqual(resp.headers.get("X-Content-Type-Options"), "nosniff")
                self.assertEqual(resp.headers.get("X-Frame-Options"), "SAMEORIGIN")
                html = resp.read().decode("utf-8")
                self.assertIn("ALP Studio", html)
                self.assertIn("LIVE AUDIT DRAWER", html)

            # 4. POST /api/settings saves .alpconfig & ~/.alp/config (0600); GET masks token
            st_code, st_res = http_json(
                "/api/settings",
                method="POST",
                payload={
                    "project": {
                        "DESIGN_LOG_DIR": "design-log",
                        "MAX_BACKUPS": 3,
                        "ALLOWED_ACTORS": "@art-director",
                        "RAW_REMOTE": str(self.central_raw),
                        "EXPORT_REMOTE": str(self.central_export),
                        "DEFAULT_PERSONAL_REMOTE": str(self.personal_remote),
                    },
                    "user": {
                        "PERSONAL_TOKEN": "gui_secret_token_9876",
                        "PERSONAL_REMOTE": str(self.personal_remote),
                        "PERSONAL_PROVIDER": "dropbox",
                        "GITHUB_USERNAME": "sara-designer",
                    },
                },
            )
            self.assertEqual(st_code, 200, st_res)
            self.assertEqual(stat.S_IMODE((self.alp_home / "config").stat().st_mode), 0o600)

            get_st_code, get_st = http_json("/api/settings")
            self.assertEqual(get_st_code, 200)
            self.assertTrue(get_st["user"]["has_token"])
            self.assertNotIn("gui_secret_token_9876", json.dumps(get_st))
            self.assertIn("9876", get_st["user"]["masked_token"])

            # 5. POST /api/push via browser upload (base64 raw + png export) & path traversal check
            raw_bytes = b"GUI_RAW_KRA_BYTES"
            png_bytes = b"\x89PNG\r\n\x1a\nFAKE_PNG_PREVIEW"
            push_code, push_res = http_json(
                "/api/push",
                method="POST",
                payload={
                    "raw_filename": "hero.kra",
                    "raw_content_b64": base64.b64encode(raw_bytes).decode("ascii"),
                    "raw_target": "characters/hero.kra",
                    "export_filename": "hero.png",
                    "export_content_b64": base64.b64encode(png_bytes).decode("ascii"),
                    "export_target": "assets/hero.png",
                    "note": "Uploaded via ALP Studio Web GUI",
                },
            )
            self.assertEqual(push_code, 200, push_res)
            self.assertEqual(push_res["version"], 1)
            self.assertEqual(push_res["raw_sha256"], sha256_bytes(raw_bytes))

            bad_push_code, bad_push = http_json(
                "/api/push",
                method="POST",
                payload={"raw_path": "../../etc/passwd", "note": "evil"},
            )
            self.assertEqual(bad_push_code, 400)
            self.assertIn("security error", bad_push["error"].lower())

            # 6. POST /api/update vaults version & POST /api/sync writes local preview
            upd_code, upd_res = http_json(
                "/api/update",
                method="POST",
                payload={"id": "characters/hero.kra", "actor": "@art-director"},
            )
            self.assertEqual(upd_code, 200, upd_res)
            self.assertEqual(upd_res["last_approver"], "@art-director")

            sync_code, sync_res = http_json("/api/sync", method="POST", payload={})
            self.assertEqual(sync_code, 200, sync_res)
            self.assertEqual(sync_res["synced"], 1)

            # 7. GET /api/state, /api/asset, /api/preview
            state_code, state_res = http_json("/api/state")
            self.assertEqual(state_code, 200)
            self.assertEqual(len(state_res["assets"]), 1)
            self.assertTrue(state_res["assets"][0]["has_local_preview"])
            self.assertGreaterEqual(len(state_res["audit"]), 4)

            asset_code, asset_res = http_json("/api/asset?id=characters/hero.kra")
            self.assertEqual(asset_code, 200)
            self.assertIn("[VERSION: 1]", asset_res["asset"]["raw_log_text"])

            with urllib.request.urlopen(f"{base_url}/api/preview?id=characters/hero.kra", timeout=10) as p_resp:
                self.assertEqual(p_resp.status, 200)
                self.assertEqual(p_resp.read(), png_bytes)

            # 8. POST /api/fetch verifies SHA-256 and purges tampered download
            fetch_code, fetch_res = http_json(
                "/api/fetch", method="POST", payload={"id": "characters/hero.kra"}
            )
            self.assertEqual(fetch_code, 200, fetch_res)
            self.assertEqual(fetch_res["verified_sha256"], sha256_bytes(raw_bytes))

            central_raw_file = self.central_raw / "characters" / "hero.kra"
            central_raw_file.write_bytes(b"TAMPERED_FROM_GUI_TEST")
            (self.proj / "Downloaded_Assets" / "characters" / "hero.kra").unlink()
            tamper_code, tamper_res = http_json(
                "/api/fetch", method="POST", payload={"id": "characters/hero.kra"}
            )
            self.assertEqual(tamper_code, 400)
            self.assertIn("SHA-256 mismatch", tamper_res["error"])
            self.assertFalse((self.proj / "Downloaded_Assets" / "characters" / "hero.kra").exists())

            # 9. GUI Auth Status, Quick Storage Connect, Publish Media & Logout
            auth_st_code, auth_st = http_json("/api/auth/status")
            self.assertEqual(auth_st_code, 200)
            self.assertTrue(auth_st["connected"])

            conn_code, conn_res = http_json(
                "/api/auth/connect",
                method="POST",
                payload={
                    "provider": "local",
                    "remote": str(self.personal_remote),
                    "github_user": "@sara-designer",
                },
            )
            self.assertEqual(conn_code, 200, conn_res)
            self.assertTrue(conn_res["smoke_test"]["ok"])

            pub_bytes = b"\x89PNG\r\n\x1a\nPUBLISHED_MEDIA"
            pub_code, pub_res = http_json(
                "/api/publish",
                method="POST",
                payload={
                    "filename": "banner.png",
                    "file_content_b64": base64.b64encode(pub_bytes).decode("ascii"),
                    "name": "docs-banner",
                    "note": "Web docs banner",
                },
            )
            self.assertEqual(pub_code, 200, pub_res)
            self.assertEqual(pub_res["sha256"], sha256_bytes(pub_bytes))
            self.assertIn("![docs-banner](", pub_res["markdown"])
            self.assertTrue((self.proj / "design-log" / "media" / "docs-banner.png.log").is_file())

            bad_pub_code, bad_pub = http_json(
                "/api/publish",
                method="POST",
                payload={"file_path": "../../etc/passwd"},
            )
            self.assertEqual(bad_pub_code, 400)
            self.assertIn("security error", bad_pub["error"].lower())

            lo_code, lo_res = http_json("/api/auth/logout", method="POST", payload={})
            self.assertEqual(lo_code, 200, lo_res)
            self.assertFalse(lo_res["connected"])
        finally:
            server.shutdown()
            server.server_close()
            if old_alp_home is None:
                os.environ.pop("ALP_HOME", None)
            else:
                os.environ["ALP_HOME"] = old_alp_home
            if old_rclone_cfg is None:
                os.environ.pop("RCLONE_CONFIG", None)
            else:
                os.environ["RCLONE_CONFIG"] = old_rclone_cfg

    def test_auth_s3_creation_smoke_test_and_publish_cli(self) -> None:
        # 1. Smart guidance when storage is unconfigured
        raw_src = self.proj / "art" / "logo.kra"
        raw_src.parent.mkdir(parents=True)
        raw_src.write_bytes(b"LOGO_RAW")
        unconf_push = self.run_alp(["push", str(raw_src), "-m", "test"])
        self.assertNotEqual(unconf_push.returncode, 0)
        self.assertIn("git alp auth", unconf_push.stderr)

        img_src = self.proj / "docs" / "diagram.png"
        img_src.parent.mkdir(parents=True)
        img_bytes = b"\x89PNG\r\n\x1a\nDIAGRAM_BYTES"
        img_src.write_bytes(img_bytes)
        unconf_pub = self.run_alp(["publish", str(img_src)])
        self.assertNotEqual(unconf_pub.returncode, 0)
        self.assertIn("git alp auth", unconf_pub.stderr)

        # 2. `git alp auth --provider s3` creates real S3 remote in isolated RCLONE_CONFIG
        s3_auth = self.run_alp([
            "auth",
            "--provider", "s3",
            "--s3-provider", "Cloudflare",
            "--endpoint", "https://r2.example.invalid",
            "--access-key", "AKIA_EXAMPLE_123",
            "--secret-key", "SECRET_EXAMPLE_456",
            "--bucket", "alp-media-bucket",
            "--github-user", "sara-designer",
            "--skip-test",
        ])
        self.assertEqual(s3_auth.returncode, 0, s3_auth.stderr)
        dump = subprocess.run(
            ["rclone", "config", "dump"],
            env=self.env, capture_output=True, text=True, check=True,
        )
        dumped_cfg = json.loads(dump.stdout)
        self.assertIn("alp-s3", dumped_cfg)
        self.assertEqual(dumped_cfg["alp-s3"]["type"], "s3")
        self.assertEqual(dumped_cfg["alp-s3"]["provider"], "Cloudflare")
        self.assertEqual(dumped_cfg["alp-s3"]["endpoint"], "https://r2.example.invalid")
        self.assertEqual(stat.S_IMODE((self.alp_home / "config").stat().st_mode), 0o600)

        # 3. `git alp auth --provider local` runs real connection smoke test end-to-end
        local_auth = self.run_alp([
            "auth",
            "--provider", "local",
            "--remote", str(self.personal_remote),
            "--github-user", "@sara-designer",
        ])
        self.assertEqual(local_auth.returncode, 0, local_auth.stderr)
        self.assertIn("smoke test PASSED", local_auth.stdout)
        self.assertEqual(list(self.personal_remote.glob(".alp-smoke-test-*")), [])

        st_res = self.run_alp(["auth", "status", "--test"])
        self.assertEqual(st_res.returncode, 0, st_res.stderr)
        self.assertIn("Connected", st_res.stdout)
        self.assertIn("smoke test PASSED", st_res.stdout)

        # 4. `git alp publish` uploads media, records SHA-256 in design-log/, prints Markdown
        pub_res = self.run_alp([
            "publish", str(img_src), "--name", "arch-diagram", "-m", "Architecture diagram"
        ])
        self.assertEqual(pub_res.returncode, 0, pub_res.stderr)
        self.assertIn("Direct URL:", pub_res.stdout)
        self.assertIn("![arch-diagram](file://", pub_res.stdout)
        pub_log = self.proj / "design-log" / "media" / "arch-diagram.png.log"
        self.assertTrue(pub_log.is_file())
        self.assertIn(sha256_bytes(img_bytes), pub_log.read_text(encoding="utf-8"))

        # 5. `git alp auth logout --purge-remote` clears credentials and deletes alp-s3 remote
        lo_res = self.run_alp(["auth", "logout", "--purge-remote"])
        self.assertEqual(lo_res.returncode, 0, lo_res.stderr)
        st_after = self.run_alp(["auth", "status"])
        self.assertEqual(st_after.returncode, 0)
        self.assertIn("Not Configured", st_after.stdout)
        dump_after = json.loads(
            subprocess.run(
                ["rclone", "config", "dump"],
                env=self.env, capture_output=True, text=True, check=True,
            ).stdout
        )
        self.assertNotIn("alp-s3", dump_after)


if __name__ == "__main__":
    unittest.main(verbosity=2)
