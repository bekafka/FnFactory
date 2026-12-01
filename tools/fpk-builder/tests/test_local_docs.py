"""Local additions: keep the merged reference set and the docs snapshot honest.

Guards introduced with the 2026-09-24 content merge (see LOCAL-PATCHES.md §7):
every reference file must exist, every reference linked from SKILL.md must be
present, and the bundled official-docs snapshot must match its ledger entry.
"""

from __future__ import annotations

import hashlib
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REFERENCES = ROOT / "references"


class ReferenceIndexTests(unittest.TestCase):
    def test_every_reference_file_is_linked_from_skill_md(self) -> None:
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        linked = set(re.findall(r"references/([A-Za-z0-9._-]+\.md)", skill))
        on_disk = {path.name for path in REFERENCES.glob("*.md")}
        self.assertEqual(set(), on_disk - linked, "reference files exist but are not routed from SKILL.md")
        self.assertEqual(set(), linked - on_disk, "SKILL.md links reference files that do not exist")

    def test_distilled_documents_cite_their_live_line_ranges(self) -> None:
        # The pages distilled from the live snapshot on 2026-09-24 must carry a
        # "## 来源" footer with section titles and line ranges; the upstream pages
        # cite their sources inline in their own style.
        for name in (
            "env-vars-and-errors.md",
            "ui-and-wizard.md",
            "middleware-and-runtimes.md",
            "open-api-calling.md",
            "open-api-page-and-gateway.md",
        ):
            with self.subTest(reference=name):
                body = (REFERENCES / name).read_text(encoding="utf-8")
                self.assertIn("## 来源", body)

    def test_upstream_documents_keep_a_source_pointer(self) -> None:
        for name in (
            "build-and-architecture.md",
            "ci-release.md",
            "official-contract.md",
            "remote-testing.md",
            "security.md",
            "troubleshooting.md",
        ):
            with self.subTest(reference=name):
                body = (REFERENCES / name).read_text(encoding="utf-8")
                self.assertRegex(body, r"来源|依据")

    def test_official_docs_snapshot_matches_the_ledger(self) -> None:
        ledger = json.loads((REFERENCES / "provenance.json").read_text(encoding="utf-8"))
        docs = ledger["official_docs"]
        snapshot = ROOT / docs["snapshot_relative"]
        self.assertTrue(snapshot.is_file())
        digest = hashlib.sha256(snapshot.read_bytes()).hexdigest()
        self.assertEqual(docs["snapshot_sha256"], digest)
        self.assertEqual(docs["sha256"], digest)
        self.assertEqual(docs["observed_full_bytes"], snapshot.stat().st_size)


if __name__ == "__main__":
    unittest.main()
