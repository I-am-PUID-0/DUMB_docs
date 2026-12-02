"""Automatic app updates cannot promote unreviewed future prose to stable."""

import copy
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import channel_sources as channels

BACK = "a" * 40
FRONT = "b" * 40
DOCS = "c" * 40
NEXT = "d" * 40
FUTURE = "e" * 40
DIGEST = "1" * 64


def pair(version="2.25.0", backend=BACK, frontend=FRONT, frontend_version="1.93.0"):
    return {
        "backend": {"version": version, "commit": backend},
        "frontend": {"version": frontend_version, "commit": frontend},
    }


def snapshot(version="2.25.0", source=BACK, frontend=FRONT, docs=DOCS,
             digest=DIGEST, eligible=True):
    return dict(version=version, source=source, frontend_source=frontend,
                docs_ref=docs, docs_hash=digest, release_eligible=eligible)


class Ancestry:
    def __init__(self, statuses=None):
        self.statuses = statuses or {}
        self.calls = []

    def request(self, path):
        self.calls.append(path)
        return {"status": self.statuses.get(path, "ahead")}


class ChannelSourcesTests(unittest.TestCase):
    def setUp(self):
        self.metadata = {
            "dev": {"version": "2.26.0", "source": FUTURE},
            "release": {
                "version": "2.24.0", "source": "f" * 40,
                "frontend_version": "1.92.0", "frontend_source": "9" * 40,
                "docs_ref": "8" * 40, "include_development": False,
            },
            "prose_snapshots": [snapshot()],
        }

    def test_stable_uses_reviewed_ancestor_prose_without_dev_version_equality(self):
        result = channels.plan_release(self.metadata, pair(backend=NEXT), Ancestry())
        self.assertEqual(result["release"]["version"], "2.25.0")
        self.assertEqual(result["release"]["docs_ref"], DOCS)
        self.assertEqual(result["release"]["prose_source"], BACK)
        self.assertEqual(result["dev"], self.metadata["dev"])
        self.assertEqual(self.metadata["release"]["version"], "2.24.0")

    def test_future_sampled_silo_prose_never_promotes_even_when_sources_are_ancestors(self):
        self.metadata["prose_snapshots"].append(
            snapshot(version="2.25.1", source=FUTURE, frontend=NEXT,
                     docs="7" * 40, digest="2" * 64, eligible=False)
        )
        result = channels.plan_release(
            self.metadata, pair(version="2.26.0", backend="6" * 40, frontend="5" * 40),
            Ancestry(),
        )
        self.assertEqual(result["release"]["docs_ref"], DOCS)
        self.assertEqual(result["release"]["prose_version"], "2.25.0")
        self.assertNotEqual(result["release"]["docs_ref"], "7" * 40)

    def test_future_version_snapshot_is_excluded_even_with_misleading_ancestry(self):
        self.metadata["prose_snapshots"].append(
            snapshot(version="2.26.0", docs="7" * 40)
        )
        result = channels.plan_release(self.metadata, pair(), Ancestry())
        self.assertEqual(result["release"]["docs_ref"], DOCS)

    def test_backend_and_frontend_prose_requirements_both_must_be_released(self):
        self.metadata["prose_snapshots"].append(snapshot(source=NEXT, frontend=FUTURE, docs="7" * 40))
        api = Ancestry({f"/repos/{channels.FRONTEND}/compare/{FUTURE}...{FRONT}": "behind"})
        result = channels.plan_release(self.metadata, pair(backend=NEXT), api)
        self.assertEqual(result["release"]["docs_ref"], DOCS)
        self.assertTrue(any(channels.FRONTEND + "/compare/" in path for path in api.calls))

    def test_stable_sources_advance_without_a_newer_compatible_prose_candidate(self):
        self.metadata["prose_snapshots"] = []
        result = channels.plan_release(self.metadata, pair(), Ancestry())
        self.assertEqual(result["release"]["version"], "2.25.0")
        self.assertEqual(result["release"]["docs_ref"], "8" * 40)
        self.assertEqual(result["release"]["prose_version"], "2.24.0")
        self.assertEqual(result["release"]["prose_source"], "f" * 40)
        self.assertFalse(result["release"]["include_development"])

    def test_same_backend_release_can_adopt_reviewed_prose_and_frontend_release(self):
        first = channels.plan_release(self.metadata, pair(), Ancestry())
        first["prose_snapshots"].append(snapshot(docs=NEXT, digest="2" * 64))
        result = channels.plan_release(first, pair(frontend=FUTURE, frontend_version="1.94.0"), Ancestry())
        self.assertEqual(result["release"]["version"], "2.25.0")
        self.assertEqual(result["release"]["frontend_source"], FUTURE)
        self.assertEqual(result["release"]["docs_ref"], NEXT)

    def test_moved_tags_and_downgrades_are_refused_for_both_applications(self):
        current = channels.plan_release(self.metadata, pair(), Ancestry())
        targets = [
            pair(backend=NEXT), pair(version="2.24.0"),
            pair(frontend=NEXT), pair(frontend_version="1.92.0"),
        ]
        for target in targets:
            with self.subTest(target=target), self.assertRaises(channels.SyncError):
                channels.plan_release(current, target, Ancestry())

    def test_unknown_ancestry_response_is_not_inferred_as_compatible(self):
        api = Ancestry({f"/repos/{channels.BACKEND}/compare/{BACK}...{NEXT}": None})
        with self.assertRaisesRegex(channels.SyncError, "recognized status"):
            channels.plan_release(self.metadata, pair(backend=NEXT), api)

    def test_development_has_exact_app_and_prose_pins_but_no_release_eligibility(self):
        result = channels.plan_development(self.metadata, DOCS, DIGEST, pair(backend=NEXT))
        self.assertEqual(result["dev"]["docs_ref"], DOCS)
        self.assertEqual(result["dev"]["source"], NEXT)
        self.assertEqual(result["dev"]["frontend_source"], FRONT)
        self.assertEqual(result["prose_snapshots"][-1], snapshot(source=NEXT, eligible=False))

    def test_metadata_only_head_change_does_not_create_another_snapshot(self):
        first = channels.plan_development(self.metadata, DOCS, DIGEST, pair())
        second = channels.plan_development(first, NEXT, DIGEST, pair())
        self.assertEqual(second, first)
        changed = channels.plan_development(first, NEXT, "2" * 64, pair())
        self.assertEqual(changed["dev"]["docs_ref"], NEXT)
        self.assertEqual(len(changed["prose_snapshots"]), len(first["prose_snapshots"]) + 1)

    def test_automatic_snapshot_history_is_bounded_and_repeats_are_deterministic(self):
        result = copy.deepcopy(self.metadata)
        for index in range(channels.MAX_SNAPSHOTS + 2):
            result = channels.plan_development(result, f"{index:040x}", f"{index:064x}", pair())
        self.assertEqual(len(result["prose_snapshots"]), channels.MAX_SNAPSHOTS)
        same = channels.plan_development(result, "f" * 40, f"{index:064x}", pair())
        self.assertEqual(same, result)

    def test_missing_or_nonboolean_release_review_flag_is_refused(self):
        for flag in (None, "true", 1):
            candidate = snapshot()
            candidate["release_eligible"] = flag
            with self.subTest(flag=flag), self.assertRaises(channels.SyncError):
                channels.checked_snapshot(candidate)

    def test_release_eligible_prose_must_match_its_committed_content(self):
        with patch.object(channels.subprocess, "run") as comparison, patch.object(
            channels, "docs_fingerprint", return_value="2" * 64
        ) as fingerprint:
            comparison.return_value.returncode = 0
            with self.assertRaisesRegex(channels.SyncError, "authored digest"):
                channels.validate_reviewed_snapshots(Path("."), self.metadata, NEXT)
            fingerprint.assert_called_once_with(Path("."), DOCS)

    def test_unreachable_or_unknown_docs_snapshot_is_refused_before_reading_content(self):
        for code in (1, 128):
            with self.subTest(code=code), patch.object(
                channels.subprocess, "run"
            ) as comparison, patch.object(channels, "docs_fingerprint") as fingerprint:
                comparison.return_value.returncode = code
                with self.assertRaisesRegex(channels.SyncError, "not contained"):
                    channels.validate_reviewed_snapshots(Path("."), self.metadata, NEXT)
                fingerprint.assert_not_called()

    def test_automatic_dev_snapshot_never_becomes_release_proof_by_validation(self):
        self.metadata["prose_snapshots"] = [snapshot(eligible=False)]
        with patch.object(channels.subprocess, "run") as comparison, patch.object(
            channels, "docs_fingerprint"
        ) as fingerprint:
            channels.validate_reviewed_snapshots(Path("."), self.metadata, NEXT)
            comparison.assert_not_called()
            fingerprint.assert_not_called()


class AuthoredFingerprintTests(unittest.TestCase):
    def test_only_tracked_authored_pages_and_navigation_affect_the_digest(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            subprocess.run(["git", "init", "--quiet"], cwd=root, check=True)
            (root / "docs/assets").mkdir(parents=True)
            files = {
                "docs/index.md": "# DUMB\n",
                "mkdocs.yml": "nav: [index.md]\n",
                "docs-versions.json": "{}\n",
                "frontend-media.json": "{}\n",
                "CHANGELOG.md": "generated release\n",
                "docs/assets/media.webp": "generated media",
            }
            for path, content in files.items():
                (root / path).write_text(content)
            subprocess.run(["git", "add", "."], cwd=root, check=True)
            before = channels.docs_fingerprint(root)
            for path in ("docs-versions.json", "frontend-media.json", "CHANGELOG.md", "docs/assets/media.webp"):
                (root / path).write_text("updated metadata or media\n")
            (root / "docs/untracked.md").write_text("not accepted source\n")
            self.assertEqual(channels.docs_fingerprint(root), before)
            (root / "docs/index.md").write_text("# An authored improvement\n")
            after = channels.docs_fingerprint(root)
            self.assertNotEqual(after, before)
            (root / "mkdocs.yml").write_text("nav: [index.md, guide.md]\n")
            self.assertNotEqual(channels.docs_fingerprint(root), after)


if __name__ == "__main__":
    unittest.main()
