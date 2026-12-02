#!/usr/bin/env python3
"""Accept only the exact media tree validated in this trusted refresh run.

The publishing job reads GitHub metadata; it never checks out or executes the
candidate branch. The expected tree comes from the trusted apply step, before
the PR action. A branch name or an allowed-path list alone is not approval.
"""

from __future__ import annotations

import argparse
import os
from pathlib import Path, PurePosixPath
import re
import sys
import time

if __package__:
    from . import refresh_frontend_media as media
    from .automate_docs_release import checks_ready, master_head
    from .sync_release import (
        DOCS,
        GitHub,
        SyncError,
        assert_publisher,
        checked_sha,
        write_outputs,
    )
else:
    import refresh_frontend_media as media
    from automate_docs_release import checks_ready, master_head
    from sync_release import (
        DOCS,
        GitHub,
        SyncError,
        assert_publisher,
        checked_sha,
        write_outputs,
    )

ROOT = Path(__file__).resolve().parents[1]
BRANCH = "docs-frontend-media-refresh"
AUTHOR = "I-am-PUID-0"
TITLE = "docs: refresh frontend screenshots and walkthroughs"
METADATA = {"docs-versions.json", "frontend-media.json"}
ASSET = re.compile(
    r"docs/assets/images/guides/(?:frontend|showcase)/channels/(?:release|dev)/"
    r"[0-9a-f]{12}-[0-9a-f]{12}-[0-9a-f]{12}/"
    r"(?:[a-z0-9][a-z0-9._-]*/)*[a-z0-9][a-z0-9._-]*"
    r"\.(?:json|webp|webm|mp4|vtt|txt)\Z"
)


def media_pr(api: GitHub, number: int) -> dict:
    pr = api.request(f"/repos/{DOCS}/pulls/{number}")
    if not isinstance(pr, dict) or pr.get("number") != number:
        raise SyncError("The media PR response does not match the requested PR.")
    if pr.get("state") == "closed":
        return {}
    if (
        pr.get("state") != "open"
        or pr.get("merged") is not False
        or pr.get("draft") is not False
        or pr.get("user", {}).get("login") != AUTHOR
        or pr.get("head", {}).get("ref") != BRANCH
        or pr.get("head", {}).get("repo", {}).get("full_name") != DOCS
        or pr.get("base", {}).get("ref") != "master"
        or pr.get("base", {}).get("repo", {}).get("full_name") != DOCS
        or pr.get("title") != TITLE
        or type(pr.get("changed_files")) is not int
        or not 1 <= pr["changed_files"] <= 3000
    ):
        raise SyncError("The PR is not the expected managed media candidate.")
    return {
        "head": checked_sha(pr["head"].get("sha"), "Media PR head"),
        "base": checked_sha(pr["base"].get("sha"), "Media PR base"),
        "changed_files": pr["changed_files"],
    }


def validate_changes(api: GitHub, number: int, candidate: dict, tree: str) -> None:
    """Bind every changed ordinary file to the trusted complete Git tree."""
    commit = api.request(f"/repos/{DOCS}/git/commits/{candidate['head']}")
    if (
        not isinstance(commit, dict)
        or commit.get("sha") != candidate["head"]
        or commit.get("tree", {}).get("sha") != tree
    ):
        raise SyncError("The media PR tree differs from this run's trusted apply tree.")
    comparison = api.request(
        f"/repos/{DOCS}/compare/{candidate['base']}...{candidate['head']}"
    )
    if (
        comparison.get("status") != "ahead"
        or comparison.get("behind_by") != 0
        or comparison.get("base_commit", {}).get("sha") != candidate["base"]
        or comparison.get("merge_base_commit", {}).get("sha") != candidate["base"]
    ):
        raise SyncError("The media branch does not contain validated master.")
    files = []
    for page in range(1, 31):
        batch = api.request(
            f"/repos/{DOCS}/pulls/{number}/files?per_page=100&page={page}"
        )
        if not isinstance(batch, list) or len(batch) > 100:
            raise SyncError("The media PR file inventory is incomplete.")
        files.extend(batch)
        if len(batch) < 100:
            break
    if len(files) != candidate["changed_files"]:
        raise SyncError("The media PR file inventory is incomplete.")
    paths = set()
    assets = 0
    for entry in files:
        path = entry.get("filename") if isinstance(entry, dict) else None
        if (
            not isinstance(path, str)
            or str(PurePosixPath(path)) != path
            or ".." in PurePosixPath(path).parts
            or path in paths
            or "previous_filename" in entry
            or (path in METADATA and entry.get("status") != "modified")
            or (
                path not in METADATA
                and (not ASSET.fullmatch(path) or entry.get("status") != "added")
            )
        ):
            raise SyncError(
                "The media PR may only modify its catalogs and add new channel assets."
            )
        checked_sha(entry.get("sha"), "Media file blob")
        paths.add(path)
        assets += path not in METADATA
    if "frontend-media.json" not in paths or not assets:
        raise SyncError("The media PR must include its catalog and new channel assets.")
    inventory = api.request(f"/repos/{DOCS}/git/trees/{tree}?recursive=1")
    if (
        not isinstance(inventory, dict)
        or inventory.get("sha") != tree
        or inventory.get("truncated") is not False
        or not isinstance(inventory.get("tree"), list)
    ):
        raise SyncError("The media Git tree inventory is incomplete.")
    entries = {}
    for entry in inventory["tree"]:
        if (
            not isinstance(entry, dict)
            or not isinstance(entry.get("path"), str)
            or entry["path"] in entries
        ):
            raise SyncError("The media Git tree inventory is incomplete.")
        entries[entry["path"]] = entry
    for changed in files:
        entry = entries.get(changed["filename"], {})
        if (
            entry.get("type") != "blob"
            or entry.get("mode") != "100644"
            or entry.get("sha") != changed["sha"]
        ):
            raise SyncError("Changed media must be ordinary non-executable files.")


def automate(
    api: GitHub,
    number: int,
    expected_head: str,
    expected_base: str,
    expected_tree: str,
    selection: dict,
    wait: float = 1200,
    interval: float = 10,
    *,
    root: Path = ROOT,
    clock=time.monotonic,
    sleep=time.sleep,
) -> dict[str, str]:
    expected_head = checked_sha(expected_head, "Expected media PR head")
    expected_base = checked_sha(expected_base, "Expected media base")
    expected_tree = checked_sha(expected_tree, "Expected trusted media tree")
    if selection.get("docs_head") != expected_base:
        raise SyncError("The media selection belongs to another docs source.")
    assert_publisher(api)

    def noop(reason):
        return {"result": "noop", "pull_request": str(number), "reason": reason}

    candidate = media_pr(api, number)
    if not candidate:
        return noop("The media PR is already closed.")
    if candidate["head"] != expected_head or candidate["base"] != expected_base:
        return noop("The media PR no longer matches this refresh run.")
    if master_head(api) != expected_base:
        return noop("The media PR needs regeneration against current master.")
    validate_changes(api, number, candidate, expected_tree)
    media.assert_selection_current(root, selection, api, expected_base)
    deadline = clock() + wait
    while True:
        if media_pr(api, number) != candidate or master_head(api) != expected_base:
            return noop("The media PR or master changed during validation.")
        if checks_ready(api, expected_head):
            break
        remaining = deadline - clock()
        if remaining <= 0:
            return noop(
                "The current-head media checks and workflows have not all passed."
            )
        print("Waiting for current-head media checks and workflows.", flush=True)
        sleep(min(interval, remaining))
    # Revalidate application identities in the trusted checkout, never from PR
    # code. Then re-read the candidate tree, identity and checks before merge.
    media.assert_selection_current(root, selection, api, expected_base)
    if media_pr(api, number) != candidate or master_head(api) != expected_base:
        return noop("The media PR or master changed before merge.")
    validate_changes(api, number, candidate, expected_tree)
    if not checks_ready(api, expected_head):
        return noop("A current-head media check or workflow changed before merge.")
    # REST pins the PR head atomically; its merge API has no atomic base lease.
    if media_pr(api, number) != candidate or master_head(api) != expected_base:
        return noop("The media PR or master advanced immediately before merge.")
    merged = api.request(
        f"/repos/{DOCS}/pulls/{number}/merge",
        {"sha": expected_head, "merge_method": "squash"},
        "PUT",
    )
    if not isinstance(merged, dict) or merged.get("merged") is not True:
        raise SyncError("GitHub did not accept the exact-head media merge.")
    return {
        "result": "merged",
        "pull_request": str(number),
        "commit_sha": checked_sha(merged.get("sha"), "Merged media commit"),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pr", required=True, type=int)
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--expected-base", required=True)
    parser.add_argument("--expected-tree", required=True)
    parser.add_argument("--selection", required=True, type=Path)
    parser.add_argument("--wait", default=1200, type=float)
    parser.add_argument("--interval", default=10, type=float)
    args = parser.parse_args(argv)
    if args.pr <= 0 or not 0 <= args.wait <= 1800 or not 1 <= args.interval <= 60:
        parser.error(
            "Use a positive PR number, wait 0–1800 and interval 1–60 seconds."
        )
    try:
        token = os.environ.get("GITHUB_TOKEN")
        if os.environ.get("GITHUB_REPOSITORY") != DOCS or not token:
            raise SyncError(
                "Media merging requires the canonical docs workflow "
                "and publishing token."
            )
        result = automate(
            GitHub(token),
            args.pr,
            args.expected_head,
            args.expected_base,
            args.expected_tree,
            media.load(args.selection),
            args.wait,
            args.interval,
        )
        write_outputs(result)
        print(
            f"Frontend media: {result['result']}. {result.get('reason', '')}".rstrip()
        )
        return 0
    except (SyncError, OSError) as error:
        print(f"Frontend media stopped: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
