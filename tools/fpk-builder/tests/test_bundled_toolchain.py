"""Local additions: the vendored fnpack bundle and the relaxed version pin.

These tests are not part of upstream; see LOCAL-PATCHES.md.
"""

from __future__ import annotations

import argparse
import copy
import json
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import scripts.fpk as fpk_cli
from scripts.fpk_lib import toolchain
from scripts.fpk_lib.report import UsageError

ROOT = Path(__file__).resolve().parents[1]


class BundledLedgerTests(unittest.TestCase):
    def test_ledger_entries_match_the_shipped_binaries(self) -> None:
        ledger = toolchain.bundled_ledger()
        self.assertTrue(ledger, "bin/ledger.json must describe at least one binary")
        for key, spec in ledger.items():
            with self.subTest(host=key):
                relative = spec.get("filename")
                expected = spec.get("sha256")
                self.assertIsInstance(relative, str)
                self.assertIsInstance(expected, str)
                path = toolchain.bundled_dir() / str(relative)
                self.assertTrue(path.is_file(), path)
                self.assertEqual(expected, toolchain.file_sha256(path))

    def test_bundled_binary_is_trusted_without_the_override_flag(self) -> None:
        bundled = toolchain.bundled_fnpack_path()
        if bundled is None:
            self.skipTest(f"no bundled fnpack for host {toolchain.host_key()}")
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("FNPACK_BIN", None)
            info = toolchain.resolve_fnpack()
        self.assertEqual(bundled.resolve(), info.path)
        self.assertTrue(info.verified)
        # Local patch: linux-amd64 ships the official 1.2.3 download, so the hash
        # matches DOWNLOADS first and the binary is reported as "official-download"
        # rather than "bundled". Derive the expectation instead of assuming one.
        official = (toolchain.DOWNLOADS.get(toolchain.host_key()) or {}).get("sha256")
        expected = "official-download" if official == info.sha256 else "bundled"
        self.assertEqual(expected, info.verified_by)
        self.assertIsNotNone(info.version)


class RelaxedVersionPinTests(unittest.TestCase):
    def test_a_different_reported_version_is_not_a_hard_failure(self) -> None:
        if toolchain.bundled_fnpack_path() is None:
            self.skipTest(f"no bundled fnpack for host {toolchain.host_key()}")
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("FNPACK_BIN", None)
            with mock.patch.object(toolchain, "FNPACK_VERSION", "9.9.9"):
                info = toolchain.resolve_fnpack()
                reported = toolchain._run_version(info.path)
                if reported is None:
                    self.skipTest("this binary reports no version; it falls back to its ledger entry")
                self.assertTrue(info.verified)
                self.assertEqual(reported, info.version)
                # version_is_pinned reads the module constant at call time, so the
                # assertion must stay inside the patch block.
                self.assertFalse(info.version_is_pinned)

    def test_toolchain_report_warns_about_the_relaxed_pin(self) -> None:
        spec = toolchain.bundled_ledger().get(toolchain.host_key())
        if not isinstance(spec, dict):
            self.skipTest(f"no bundled fnpack for host {toolchain.host_key()}")
        if str(spec.get("version")) == toolchain.FNPACK_VERSION:
            self.skipTest("bundled binary carries the pinned version")
        with mock.patch.dict(os.environ, {}, clear=False):
            os.environ.pop("FNPACK_BIN", None)
            report = toolchain.toolchain_report()
        self.assertTrue(report.ok, report.errors)
        self.assertEqual("bundled", report.details["fnpack"]["verified_by"])
        self.assertTrue(any("instead of the pinned" in item for item in report.warnings))

    def test_untrusted_binary_still_needs_the_explicit_flag(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            fake = Path(temporary) / "fnpack"
            fake.write_text("#!/bin/sh\necho 'Version 1.2.9'\n", encoding="utf-8")
            fake.chmod(0o755)
            with self.assertRaises(UsageError):
                toolchain.resolve_fnpack(fake)
            info = toolchain.resolve_fnpack(fake, allow_unverified=True)
        self.assertFalse(info.verified)
        self.assertEqual("1.2.9", info.version)


class BundledInstallAndTamperTests(unittest.TestCase):
    def test_install_copies_the_bundled_binary_for_hosts_without_a_download(self) -> None:
        key = toolchain.host_key()
        spec = toolchain.bundled_ledger().get(key)
        if not isinstance(spec, dict):
            self.skipTest(f"no bundled fnpack for host {key}")
        if toolchain.DOWNLOADS.get(key, {}).get("sha256"):
            self.skipTest("this host has an official downloadable artifact")
        with tempfile.TemporaryDirectory() as temporary:
            info = toolchain.install_fnpack(temporary)
            self.assertTrue(info.path.is_file())
            self.assertTrue(info.path.stat().st_mode & 0o111)
            self.assertTrue(info.verified)
            self.assertEqual(spec.get("sha256"), info.sha256)

    def test_tampered_bundle_is_rejected(self) -> None:
        bundled = toolchain.bundled_fnpack_path()
        if bundled is None:
            self.skipTest(f"no bundled fnpack for host {toolchain.host_key()}")
        with tempfile.TemporaryDirectory() as temporary:
            fake_dir = Path(temporary)
            target = fake_dir / bundled.name
            shutil.copyfile(bundled, target)
            ledger = copy.deepcopy(
                json.loads(
                    (toolchain.bundled_dir() / "ledger.json").read_text(encoding="utf-8")
                )
            )
            (fake_dir / "ledger.json").write_text(
                json.dumps(ledger, ensure_ascii=False), encoding="utf-8"
            )
            payload = bytearray(target.read_bytes())
            payload[-1] ^= 0xFF
            target.write_bytes(bytes(payload))
            provenance = copy.deepcopy(
                json.loads(
                    (ROOT / "references" / "provenance.json").read_text(encoding="utf-8")
                )
            )
            provenance.pop("official_docs", None)
            with mock.patch.dict(
                os.environ, {"FNPACK_BUNDLED_DIR": str(fake_dir)}, clear=False
            ):
                os.environ.pop("FNPACK_BIN", None)
                with self.assertRaises(UsageError):
                    toolchain.resolve_fnpack()
                with mock.patch(
                    "scripts.fpk.load_provenance", return_value=provenance
                ):
                    report = fpk_cli.command_sources(argparse.Namespace(check=True))
        self.assertFalse(report.ok)
        self.assertTrue(
            any("bundled" in item and "drift" in item for item in report.errors),
            report.errors,
        )
        self.assertFalse(report.details["checks"]["bundled_fnpack"]["ok"])


if __name__ == "__main__":
    unittest.main()
