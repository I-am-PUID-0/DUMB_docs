"""An attempt receipt controls cost, never source/media acceptance."""

import copy
from contextlib import redirect_stdout
from datetime import datetime, timezone
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import media_refresh_attempts as attempts

NOW = 1_800_000_000


def selection():
    return {
        "schema_version": 1,
        "docs_head": "a" * 40,
        "channels": {"dev": {
            "frontend": {"commit": "b" * 40, "version": "1.94.0", "ref": "dev"},
            "backend": {"commit": "c" * 40, "version": "2.27.0", "ref": "dev"},
            "tooling_sha256": "d" * 64,
            "catalog_sha256": "e" * 64,
            "dataset_sha256": "f" * 64,
        }},
        "docs_versions": {
            "dev": {"source": "c" * 40, "frontend_source": "b" * 40,
                    "docs_ref": "a" * 40, "docs_hash": "1" * 64},
            "release": {"docs_ref": "2" * 40, "docs_hash": "3" * 64},
            "prose_snapshots": [{"docs_ref": "a" * 40, "docs_hash": "1" * 64,
                                 "release_eligible": False}],
        },
    }


class ScheduledAttemptsTests(unittest.TestCase):
    def setUp(self):
        self.selected = selection()
        self.receipt = {"schema_version": 1,
                        "candidate": attempts.candidate_key(self.selected),
                        "attempted_at": NOW - 60}

    def decide(self, selected=None, receipt=None, **kwargs):
        return attempts.decide(
            self.selected if selected is None else selected,
            self.receipt if receipt is None else receipt,
            event=kwargs.pop("event", "schedule"), now=kwargs.pop("now", NOW),
            **kwargs,
        )

    def test_an_already_accepted_noop_never_starts_capture(self):
        selected = {**self.selected, "channels": {}}
        self.assertFalse(self.decide(selected, event="workflow_dispatch")["capture"])

    def test_identical_pending_attempt_is_not_rebuilt_every_poll(self):
        before = copy.deepcopy(self.selected)
        decision = self.decide()
        self.assertFalse(decision["capture"])
        self.assertEqual(decision["retry_after"], NOW - 60 + attempts.COOLDOWN_SECONDS)
        self.assertEqual(self.selected, before, "The source selection must remain untouched")
        self.assertNotIn("accepted", decision)

    def test_cooldown_expires_at_six_hours_and_does_not_slide_on_skips(self):
        expiry = self.receipt["attempted_at"] + attempts.COOLDOWN_SECONDS
        self.assertFalse(self.decide(now=expiry - 1)["capture"])
        self.assertTrue(self.decide(now=expiry)["capture"])
        self.assertEqual(self.receipt["attempted_at"], NOW - 60)

    def test_new_sources_capture_inputs_or_prose_bypass_previous_attempt_cooldown(self):
        changes = [
            ("channels", "dev", "frontend", "commit"),
            ("channels", "dev", "backend", "commit"),
            ("channels", "dev", "tooling_sha256"),
            ("channels", "dev", "catalog_sha256"),
            ("channels", "dev", "dataset_sha256"),
            ("docs_versions", "dev", "docs_hash"),
            ("docs_versions", "release", "docs_hash"),
        ]
        for path in changes:
            with self.subTest(path=path):
                selected = copy.deepcopy(self.selected)
                node = selected
                for component in path[:-1]:
                    node = node[component]
                node[path[-1]] = "9" * len(node[path[-1]])
                self.assertTrue(self.decide(selected)["capture"])
        selected = copy.deepcopy(self.selected)
        selected["docs_versions"]["prose_snapshots"][0]["release_eligible"] = True
        self.assertTrue(self.decide(selected)["capture"])

    def test_a_version_only_docs_head_does_not_reset_the_retry_budget(self):
        selected = copy.deepcopy(self.selected)
        selected["docs_head"] = "9" * 40
        selected["docs_versions"]["dev"]["docs_ref"] = "9" * 40
        selected["docs_versions"]["prose_snapshots"][0]["docs_ref"] = "9" * 40
        self.assertFalse(self.decide(selected)["capture"])
        # A renderer-only repair is still immediate when explicitly pushed.
        self.assertTrue(self.decide(selected, event="push")["capture"])

    def test_explicit_triggers_and_force_bypass_scheduled_cooldown(self):
        for event in ("workflow_dispatch", "push", "repository_dispatch"):
            with self.subTest(event=event):
                self.assertTrue(self.decide(event=event)["capture"])
        self.assertTrue(self.decide(force=True)["capture"])

    def test_cache_misses_corruption_future_time_and_wrong_candidate_cannot_suppress(self):
        invalid = [None, [], {},
                   {**self.receipt, "schema_version": True},
                   {**self.receipt, "schema_version": 2},
                   {**self.receipt, "candidate": "0" * 64},
                   {**self.receipt, "attempted_at": NOW + 1},
                   {**self.receipt, "attempted_at": -1},
                   {**self.receipt, "attempted_at": True},
                   {**self.receipt, "attempted_at": str(NOW)}]
        for receipt in invalid:
            with self.subTest(receipt=receipt):
                self.assertTrue(attempts.decide(
                    self.selected, receipt, event="schedule", now=NOW
                )["capture"])

    def test_missing_or_malformed_selection_is_not_inferred_as_current(self):
        for selected in ({}, {**self.selected, "channels": []},
                         {**self.selected, "schema_version": True}):
            with self.subTest(selection=selected), self.assertRaises(ValueError):
                attempts.candidate_key(selected)


class ReceiptCLITests(unittest.TestCase):
    def test_record_then_hold_leaves_plan_and_receipt_bytes_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, receipt = root / "selection.json", root / "cache/receipt.json"
            output, summary = root / "output", root / "summary"
            source.write_text(json.dumps(selection()))
            original = source.read_bytes()
            environment = {"GITHUB_EVENT_NAME": "schedule", "GITHUB_OUTPUT": str(output),
                           "GITHUB_STEP_SUMMARY": str(summary)}
            args = ["decide", "--selection", str(source), "--receipt", str(receipt)]
            with patch.dict(os.environ, environment, clear=True), patch.object(attempts.time, "time", return_value=NOW), patch.object(attempts, "source_ready_after", return_value=0):
                self.assertEqual(attempts.main(args), 0)
                first = receipt.read_bytes()
                self.assertIn("capture=true", output.read_text())
                output.write_text("")
                self.assertEqual(attempts.main(args), 0)
                self.assertIn("capture=false", output.read_text())
            self.assertEqual(receipt.read_bytes(), first)
            self.assertEqual(source.read_bytes(), original)
            self.assertIn("No accepted media changed", summary.read_text())

    def test_bad_cache_files_are_ignored_without_executing_or_following_them(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            receipt, external = root / "receipt.json", root / "external"
            self.assertIsNone(attempts.read_receipt(receipt))
            for contents in ("not JSON", "[]", " " * 8193):
                receipt.write_text(contents)
                self.assertIsNone(attempts.read_receipt(receipt))
            external.write_text(json.dumps({"schema_version": 1}))
            receipt.unlink()
            receipt.symlink_to(external)
            self.assertIsNone(attempts.read_receipt(receipt))

    def test_bad_or_unwritable_cache_storage_cannot_block_capture_or_write_elsewhere(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, external = root / "selection.json", root / "external"
            source.write_text(json.dumps(selection()))
            external.write_text("preserve external contents")
            linked = root / "linked"
            linked.symlink_to(external)
            folder = root / "folder"
            folder.mkdir()
            for receipt in (linked, folder):
                with self.subTest(receipt=receipt), patch.dict(os.environ, {"GITHUB_EVENT_NAME": "schedule"}, clear=True), patch.object(attempts, "source_ready_after", return_value=0), redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(attempts.main([
                        "decide", "--selection", str(source), "--receipt", str(receipt)
                    ]), 0)
                    decision = json.loads(output.getvalue())
                    self.assertTrue(decision["capture"])
                    self.assertFalse(decision["recorded"])
            self.assertEqual(external.read_text(), "preserve external contents")
            with patch.object(attempts.os, "open", side_effect=PermissionError):
                self.assertFalse(attempts.record_attempt(root / "unwritable", "a" * 64, NOW))

    def test_settling_or_unknown_age_never_records_a_capture_attempt(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, receipt = root / "selection.json", root / "receipt.json"
            source.write_text(json.dumps(selection()))
            for result in (NOW + 60, attempts.SyncError("Unavailable")):
                with self.subTest(result=result), patch.dict(os.environ, {"GITHUB_EVENT_NAME": "schedule"}, clear=True), patch.object(attempts.time, "time", return_value=NOW), patch.object(attempts, "source_ready_after") as check, redirect_stdout(io.StringIO()) as output:
                    if isinstance(result, Exception):
                        check.side_effect = result
                    else:
                        check.return_value = result
                    self.assertEqual(attempts.main(["decide", "--selection", str(source), "--receipt", str(receipt)]), 0)
                    decision = json.loads(output.getvalue())
                    self.assertFalse(decision["capture"])
                    self.assertFalse(decision["recorded"])
                    self.assertFalse(receipt.exists())

    def test_manual_retry_bypasses_source_age_checks(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root / "selection.json"
            source.write_text(json.dumps(selection()))
            for environment in ({"GITHUB_EVENT_NAME": "workflow_dispatch"},
                                {"GITHUB_EVENT_NAME": "push", "FORCE": "true"}):
                with patch.dict(os.environ, environment, clear=True), patch.object(attempts, "source_ready_after") as check, redirect_stdout(io.StringIO()):
                    self.assertEqual(attempts.main(["decide", "--selection", str(source), "--receipt", str(root / "receipt.json")]), 0)
                    check.assert_not_called()


class SourceAgeTests(unittest.TestCase):
    def test_newest_verified_source_controls_settling_and_duplicate_sources_are_read_once(self):
        selected = selection()
        selected["channels"]["release"] = copy.deepcopy(selected["channels"]["dev"])
        class API:
            calls = []
            def request(self, path):
                self.calls.append(path)
                sha = path.rsplit("/", 1)[-1]
                age = 60 if sha == "b" * 40 else 3600
                stamp = datetime.fromtimestamp(NOW - age, timezone.utc).isoformat()
                return {"sha": sha, "commit": {"committer": {"date": stamp}}}
        api = API()
        self.assertEqual(attempts.source_ready_after(selected, api), NOW - 60 + attempts.SOURCE_SETTLE_SECONDS)
        self.assertEqual(len(api.calls), 2)

    def test_unverified_identity_or_date_never_means_settled(self):
        from unittest.mock import Mock
        for value in ({}, {"sha": "0" * 40},
                      {"sha": "b" * 40, "commit": {"committer": {"date": "bad"}}},
                      {"sha": "b" * 40, "commit": {"committer": {"date": "2026-12-16T00:00:00"}}}):
            with self.subTest(value=value), self.assertRaises(attempts.SyncError):
                attempts.source_ready_after(selection(), Mock(request=Mock(return_value=value)))


class AttemptWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        root = Path(__file__).resolve().parents[1]
        cls.workflow = yaml.load((root / ".github/workflows/refresh-frontend-media.yml").read_text(), Loader=yaml.BaseLoader)

    def test_capture_is_gated_after_discovery_and_cache_contains_only_attempt_state(self):
        discover = self.workflow["jobs"]["discover"]
        self.assertEqual(discover["outputs"]["changed"], "${{ steps.attempt.outputs.capture || 'false' }}")
        steps = discover["steps"]
        source = next(i for i, step in enumerate(steps) if step.get("id") == "sources")
        attempt = next(i for i, step in enumerate(steps) if step.get("id") == "attempt")
        self.assertGreater(attempt, source)
        self.assertEqual(steps[attempt]["if"], "steps.sources.outputs.changed == 'true'")
        caches = [step for step in steps if step.get("uses", "").startswith("actions/cache/")]
        self.assertEqual(len(caches), 2)
        for cache in caches:
            self.assertEqual(cache["with"]["path"], "${{ runner.temp }}/docs-media-attempt")
            self.assertIn("steps.candidate.outputs.key", cache["with"]["key"])
            self.assertIn("github.run_attempt", cache["with"]["key"])
        restore = next(step for step in caches if "/restore@" in step["uses"])
        self.assertIn("github.event_name == 'schedule'", restore["if"])
        save = next(step for step in caches if "/save@" in step["uses"])
        self.assertEqual(save["if"], "steps.attempt.outputs.recorded == 'true'")
        self.assertIn("needs.discover.outputs.changed == 'true'", self.workflow["jobs"]["capture"]["if"])
        self.assertIn("scripts/media_refresh_attempts.py", self.workflow["on"]["push"]["paths"])
        self.assertIn("scripts/media_render.py", self.workflow["on"]["push"]["paths"])

    def test_discovery_is_sparse_but_keeps_full_prose_ancestry(self):
        checkout = self.workflow["jobs"]["discover"]["steps"][0]["with"]
        self.assertEqual(checkout["fetch-depth"], "0")
        self.assertEqual(checkout["sparse-checkout-cone-mode"], "false")
        patterns = checkout["sparse-checkout"]
        self.assertIn("/docs/**/*.md", patterns)
        self.assertIn("/scripts/", patterns)
        self.assertNotIn("/docs/\n", patterns)


if __name__ == "__main__":
    unittest.main()
