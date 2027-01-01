"""Automatic media acceptance is bound to the trusted same-run apply tree."""

from __future__ import annotations

import contextlib
import copy
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlparse

from scripts import automate_docs_release as release
from scripts import automate_frontend_media as media

BASE, HEAD, TREE, BLOB, MERGED, OTHER = (digit * 40 for digit in "123456")
NUMBER = 220
ASSET = (
    "docs/assets/images/guides/frontend/channels/dev/"
    "0123456789ab-abcdef012345-123456abcdef/dark/dashboard.webp"
)
SELECTION = {"docs_head": BASE, "channels": {"dev": {}}}


class FakeGitHub:
    def __init__(self):
        self.pr = {
            "number": NUMBER,
            "state": "open",
            "merged": False,
            "draft": False,
            "title": media.TITLE,
            "user": {"login": media.AUTHOR},
            "head": {
                "sha": HEAD,
                "ref": media.BRANCH,
                "repo": {"full_name": media.DOCS},
            },
            "base": {
                "sha": BASE,
                "ref": "master",
                "repo": {"full_name": media.DOCS},
            },
            "changed_files": 2,
        }
        self.admin = True
        self.master = BASE
        self.files = [
            {"filename": "frontend-media.json", "status": "modified", "sha": BLOB},
            {"filename": ASSET, "status": "added", "sha": BLOB},
        ]
        self.commit = {"sha": HEAD, "tree": {"sha": TREE}, "parents": [{"sha": BASE}]}
        self.tree = {"sha": TREE, "truncated": False, "tree": []}
        self.update_tree()
        self.comparison = {
            "status": "ahead",
            "behind_by": 0,
            "base_commit": {"sha": BASE},
            "merge_base_commit": {"sha": BASE},
        }
        self.checks = [
            {
                "id": index,
                "name": name,
                "app": {"slug": app},
                "check_suite": {"id": 701 if name.startswith("Analyze (") else 702},
                "head_sha": HEAD,
                "status": "completed",
                "conclusion": "success",
            }
            for index, (name, app) in enumerate(sorted(release.CHECKS), 1)
        ]
        self.workflows = [
            {
                "id": index,
                "path": path,
                "event": event,
                "check_suite_id": 701 if path == ".github/workflows/codeql.yml" else 702,
                "head_sha": HEAD,
                "run_attempt": 1,
                "status": "completed",
                "conclusion": "success",
            }
            for index, (path, event) in enumerate(sorted(release.WORKFLOWS), 100)
        ]
        self.merge_response = {"merged": True, "sha": MERGED}
        self.calls = []
        self.check_reads = 0
        self.pr_reads = 0
        self.hook = lambda path: None

    def update_tree(self):
        self.tree["tree"] = [
            {
                "path": file["filename"],
                "type": "blob",
                "mode": "100644",
                "sha": file["sha"],
            }
            for file in self.files
        ]
        self.pr["changed_files"] = len(self.files)

    def request(self, path, data=None, method="GET"):
        self.calls.append((path, data, method))
        self.hook(path)
        prefix = f"/repos/{media.DOCS}"
        if path == prefix:
            result = {"permissions": {"admin": self.admin}}
        elif path == f"{prefix}/pulls/{NUMBER}":
            self.pr_reads += 1
            result = self.pr
        elif path == f"{prefix}/git/ref/heads/master":
            result = {"object": {"sha": self.master}}
        elif path == f"{prefix}/git/commits/{HEAD}":
            result = self.commit
        elif path.startswith(f"{prefix}/compare/"):
            result = self.comparison
        elif path.startswith(f"{prefix}/pulls/{NUMBER}/files?"):
            page = int(parse_qs(urlparse(path).query)["page"][0])
            result = self.files[(page - 1) * 100 : page * 100]
        elif path == f"{prefix}/git/trees/{TREE}?recursive=1":
            result = self.tree
        elif "/check-runs?" in path:
            self.check_reads += 1
            page = int(parse_qs(urlparse(path).query)["page"][0])
            result = {
                "total_count": len(self.checks),
                "check_runs": self.checks[(page - 1) * 100 : page * 100],
            }
        elif "/actions/runs?" in path:
            page = int(parse_qs(urlparse(path).query)["page"][0])
            result = {
                "total_count": len(self.workflows),
                "workflow_runs": self.workflows[(page - 1) * 100 : page * 100],
            }
        elif path == f"{prefix}/pulls/{NUMBER}/merge" and method == "PUT":
            result = self.merge_response
        else:
            raise AssertionError(f"Unexpected API call: {method} {path}")
        return copy.deepcopy(result)

    @property
    def merges(self):
        return [call for call in self.calls if call[2] != "GET"]


class AutomaticMediaTests(unittest.TestCase):
    def setUp(self):
        self.api = FakeGitHub()
        self.freshness = self.enterContext(
            patch.object(media.media, "assert_selection_current")
        )

    def run_media(self, **kwargs):
        with contextlib.redirect_stdout(io.StringIO()):
            return media.automate(
                self.api,
                NUMBER,
                kwargs.pop("expected_head", HEAD),
                kwargs.pop("expected_base", BASE),
                kwargs.pop("expected_tree", TREE),
                kwargs.pop("selection", copy.deepcopy(SELECTION)),
                wait=kwargs.pop("wait", 0),
                **kwargs,
            )

    def assert_rejected(self, message):
        with self.assertRaisesRegex(media.SyncError, message):
            self.run_media()
        self.assertEqual(self.api.merges, [])

    def test_only_same_run_tree_with_current_checks_merges_exact_head(self):
        self.assertEqual(
            self.run_media(),
            {"result": "merged", "pull_request": str(NUMBER), "commit_sha": MERGED},
        )
        self.assertEqual(
            self.api.merges,
            [
                (
                    f"/repos/{media.DOCS}/pulls/{NUMBER}/merge",
                    {"sha": HEAD, "merge_method": "squash"},
                    "PUT",
                )
            ],
        )
        self.assertEqual(self.api.check_reads, 2)
        self.assertEqual(self.freshness.call_count, 2)
        self.freshness.assert_called_with(media.ROOT, SELECTION, self.api, BASE)
        self.assertEqual(
            sum("/git/commits/" in call[0] for call in self.api.calls), 2
        )

    def test_closed_or_merged_pr_is_idempotent_noop(self):
        for merged in (False, True):
            with self.subTest(merged=merged):
                self.api.pr.update(state="closed", merged=merged)
                self.assertEqual(self.run_media()["result"], "noop")
                self.assertEqual(self.api.merges, [])

    def test_generated_identity_cannot_be_replaced_by_same_branch_name(self):
        changes = [
            lambda pr: pr.update(draft=True),
            lambda pr: pr.update(title="Please merge these assets"),
            lambda pr: pr["user"].update(login="another-user"),
            lambda pr: pr["head"].update(ref="different-branch"),
            lambda pr: pr["head"]["repo"].update(full_name="example/fork"),
            lambda pr: pr["base"].update(ref="dev"),
            lambda pr: pr["base"]["repo"].update(full_name="example/other"),
            lambda pr: pr.update(state="unknown"),
        ]
        for index, change in enumerate(changes):
            with self.subTest(index=index):
                self.api = FakeGitHub()
                change(self.api.pr)
                self.assert_rejected("expected managed")

    def test_expected_head_and_base_must_match_candidate_and_current_master(self):
        for field in ("head", "base", "master"):
            with self.subTest(field=field):
                self.api = FakeGitHub()
                if field == "master":
                    self.api.master = OTHER
                else:
                    self.api.pr[field]["sha"] = OTHER
                self.assertEqual(self.run_media()["result"], "noop")
                self.assertEqual(self.api.merges, [])

    def test_admin_token_is_required_before_candidate_read(self):
        self.api.admin = False
        self.assert_rejected("admin")
        self.assertEqual(len(self.api.calls), 1)

    def test_allowed_paths_do_not_authorize_a_different_full_tree(self):
        self.api.commit["tree"]["sha"] = OTHER
        self.assert_rejected("trusted apply tree")

    def test_expected_base_can_have_intermediate_generated_commits(self):
        self.api.commit["parents"] = [{"sha": OTHER}]
        self.assertEqual(self.run_media()["result"], "merged")
        changes = [
            lambda comparison: comparison.update(status="diverged"),
            lambda comparison: comparison.update(behind_by=1),
            lambda comparison: comparison["base_commit"].update(sha=OTHER),
            lambda comparison: comparison["merge_base_commit"].update(sha=OTHER),
        ]
        for index, change in enumerate(changes):
            with self.subTest(index=index):
                self.api = FakeGitHub()
                change(self.api.comparison)
                self.assert_rejected("contain validated master")

    def test_only_catalog_modifications_and_new_asset_files_are_allowed(self):
        changes = [
            (".github/workflows/deploy.yml", "modified"),
            ("scripts/automate_frontend_media.py", "added"),
            ("docs/index.md", "modified"),
            (ASSET, "modified"),
            (ASSET, "removed"),
            (ASSET, "renamed"),
            ("docs-versions.json", "added"),
            (ASSET.replace("/channels/dev/", "/channels/other/"), "added"),
            (ASSET.replace("/dark/", "/../"), "added"),
            (ASSET.replace("dashboard.webp", "script.sh"), "added"),
        ]
        for path, status in changes:
            with self.subTest(path=path, status=status):
                self.api = FakeGitHub()
                self.api.files.append({"filename": path, "status": status, "sha": BLOB})
                self.api.update_tree()
                self.assert_rejected("only modify its catalogs")

    def test_metadata_promotion_is_allowed_with_validated_new_media(self):
        self.api.files.append(
            {"filename": "docs-versions.json", "status": "modified", "sha": BLOB}
        )
        self.api.update_tree()
        self.assertEqual(self.run_media()["result"], "merged")

    def test_asset_replacement_and_renaming_cannot_hide_in_allowed_prefixes(self):
        self.api.files[1]["previous_filename"] = ASSET.replace("dashboard", "old")
        self.assert_rejected("only modify its catalogs")

    def test_catalog_without_assets_or_assets_without_catalog_are_rejected(self):
        for remove in (0, 1):
            with self.subTest(remove=remove):
                self.api = FakeGitHub()
                self.api.files.pop(remove)
                self.api.update_tree()
                self.assert_rejected("catalog and new channel assets")

    def test_symlinks_executables_and_gitlinks_are_rejected(self):
        for mode, kind in (
            ("120000", "blob"), ("100755", "blob"), ("160000", "commit")
        ):
            with self.subTest(mode=mode):
                self.api = FakeGitHub()
                self.api.tree["tree"][1].update(mode=mode, type=kind)
                self.assert_rejected("ordinary non-executable")

    def test_tree_inventory_must_be_complete_and_match_changed_blob_hashes(self):
        changes = [
            lambda tree: tree.update(truncated=True),
            lambda tree: tree.update(sha=OTHER),
            lambda tree: tree["tree"].append(copy.deepcopy(tree["tree"][0])),
        ]
        for index, change in enumerate(changes):
            with self.subTest(index=index):
                self.api = FakeGitHub()
                change(self.api.tree)
                self.assert_rejected("inventory is incomplete")
        self.api = FakeGitHub()
        self.api.tree["tree"][1]["sha"] = OTHER
        self.assert_rejected("ordinary non-executable")

    def test_asset_file_pagination_preserves_every_generated_file(self):
        self.api.files.extend(
            {
                "filename": ASSET.replace("dashboard", f"image-{i}"),
                "status": "added",
                "sha": BLOB,
            }
            for i in range(205)
        )
        self.api.update_tree()
        self.assertEqual(self.run_media()["result"], "merged")
        self.assertEqual(sum("/files?" in call[0] for call in self.api.calls), 6)

    def test_missing_or_duplicate_file_inventory_fails_closed(self):
        self.api.pr["changed_files"] += 1
        self.assert_rejected("inventory is incomplete")
        self.api = FakeGitHub()
        self.api.files.append(copy.deepcopy(self.api.files[1]))
        self.api.pr["changed_files"] = len(self.api.files)
        self.assert_rejected("only modify its catalogs")

    def test_missing_failed_queued_and_wrong_app_checks_do_not_merge(self):
        changes = [
            lambda api: api.checks.pop(),
            lambda api: api.checks[0].update(conclusion="failure"),
            lambda api: api.checks[0].update(status="queued", conclusion=None),
            lambda api: api.checks[0]["app"].update(slug="different-app"),
        ]
        for index, change in enumerate(changes):
            with self.subTest(index=index):
                self.api = FakeGitHub()
                change(self.api)
                self.assertEqual(self.run_media()["result"], "noop")
                self.assertEqual(self.api.merges, [])

    def test_new_queued_workflow_attempt_blocks_preexisting_successful_checks(self):
        rerun = copy.deepcopy(self.api.workflows[0])
        rerun.update(run_attempt=2, status="queued", conclusion=None)
        self.api.workflows.append(rerun)
        self.assertEqual(self.run_media()["result"], "noop")
        self.assertEqual(self.api.merges, [])

    def test_source_selection_must_belong_to_the_trusted_base(self):
        with self.assertRaisesRegex(media.SyncError, "another docs source"):
            self.run_media(selection={**SELECTION, "docs_head": OTHER})
        self.assertEqual(self.api.calls, [])

    def test_trusted_sha_inputs_must_be_full_immutable_ids(self):
        for name in ("expected_head", "expected_base", "expected_tree"):
            with self.subTest(name=name):
                with self.assertRaisesRegex(media.SyncError, "full immutable"):
                    self.run_media(**{name: "master"})
                self.assertEqual(self.api.calls, [])

    def test_source_drift_before_wait_or_before_merge_prevents_acceptance(self):
        for when in (1, 2):
            with self.subTest(when=when):
                self.api = FakeGitHub()
                self.freshness.reset_mock()
                self.freshness.side_effect = (
                    [media.SyncError("Source changed")]
                    if when == 1
                    else [None, media.SyncError("Source changed")]
                )
                self.assert_rejected("Source changed")
                self.assertEqual(self.freshness.call_count, when)

    def test_wait_is_bounded_and_can_observe_current_checks_finish(self):
        self.api.checks[0].update(status="queued", conclusion=None)
        sleeps = []

        def complete(seconds):
            sleeps.append(seconds)
            self.api.checks[0].update(status="completed", conclusion="success")

        self.assertEqual(
            self.run_media(wait=20, clock=lambda: 0, sleep=complete)["result"], "merged"
        )
        self.assertEqual(sleeps, [10])
        self.api = FakeGitHub()
        self.api.checks[0].update(status="queued", conclusion=None)
        sleeps = []
        self.assertEqual(
            self.run_media(
                wait=3, clock=lambda: len(sleeps) * 2, sleep=sleeps.append
            )["result"],
            "noop",
        )
        self.assertEqual(sleeps, [3, 1])
        self.assertEqual(self.api.merges, [])

    def test_head_change_while_waiting_is_a_noop(self):
        self.api.checks[0].update(status="queued", conclusion=None)

        def change(seconds):
            self.api.pr["head"]["sha"] = OTHER

        self.assertEqual(
            self.run_media(wait=10, clock=lambda: 0, sleep=change)["result"], "noop"
        )
        self.assertEqual(self.api.merges, [])

    def test_final_source_recheck_is_followed_by_tree_identity_and_check_rereads(self):
        def change(root, selection, api, base):
            if self.freshness.call_count == 2:
                api.commit["tree"]["sha"] = OTHER

        self.freshness.side_effect = change
        self.assert_rejected("trusted apply tree")

    def test_new_failure_or_master_advance_during_final_checks_prevents_merge(self):
        for kind in ("check", "workflow", "master", "head"):
            with self.subTest(kind=kind):
                self.api = FakeGitHub()

                def change(path):
                    if "/check-runs?" in path and self.api.check_reads == 1:
                        if kind == "check":
                            self.api.checks[0]["conclusion"] = "failure"
                        elif kind == "workflow":
                            self.api.workflows[0].update(
                                run_attempt=2, status="queued", conclusion=None
                            )
                        elif kind == "master":
                            self.api.master = OTHER
                        else:
                            self.api.pr["head"]["sha"] = OTHER

                self.api.hook = change
                self.assertEqual(self.run_media()["result"], "noop")
                self.assertEqual(self.api.merges, [])

    def test_refused_merge_is_not_reported_as_success(self):
        self.api.merge_response = {"merged": False}
        with self.assertRaisesRegex(media.SyncError, "did not accept"):
            self.run_media()
        self.assertEqual(len(self.api.merges), 1)

    def test_cli_requires_canonical_workflow_token_and_explicit_trust_inputs(self):
        with tempfile.TemporaryDirectory() as temporary:
            selection = Path(temporary) / "selection.json"
            selection.write_text(json.dumps(SELECTION))
            args = [
                "--pr", str(NUMBER),
                "--expected-head", HEAD,
                "--expected-base", BASE,
                "--expected-tree", TREE,
                "--selection", str(selection),
                "--wait", "0",
            ]
            with (
                patch.dict(os.environ, {}, clear=True),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                self.assertEqual(media.main(args), 1)
            output = Path(temporary) / "output"
            with (
                patch.dict(
                    os.environ,
                    {
                        "GITHUB_REPOSITORY": media.DOCS,
                        "GITHUB_TOKEN": "fixture-token",
                        "GITHUB_OUTPUT": str(output),
                    },
                    clear=True,
                ),
                patch.object(media, "GitHub", return_value=self.api),
                contextlib.redirect_stdout(io.StringIO()),
            ):
                self.assertEqual(media.main(args), 0)
            self.assertIn("result=merged\n", output.read_text())
            self.assertIn(f"commit_sha={MERGED}\n", output.read_text())

    def test_cli_refuses_unbounded_or_invalid_polling(self):
        args = [
            "--pr", str(NUMBER),
            "--expected-head", HEAD,
            "--expected-base", BASE,
            "--expected-tree", TREE,
            "--selection", "selection.json",
        ]
        for option, value in (
            ("--wait", "1801"), ("--wait", "nan"), ("--wait", "-1"),
            ("--interval", "0"), ("--interval", "61"), ("--pr", "0"),
        ):
            with self.subTest(option=option, value=value):
                with (
                    contextlib.redirect_stderr(io.StringIO()),
                    self.assertRaises(SystemExit) as stopped,
                ):
                    media.main(args + [option, value])
                self.assertEqual(stopped.exception.code, 2)
                self.assertEqual(self.api.calls, [])


if __name__ == "__main__":
    unittest.main()
