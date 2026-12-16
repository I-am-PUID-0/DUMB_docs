#!/usr/bin/env python3
"""Bound scheduled retries without treating an attempt as accepted media.

Only a tiny JSON receipt is cached; plans, media and executable build output are
never restored here. Missing or invalid receipts permit the normal full capture.
Explicit runs and pushes bypass the scheduled cooldown. All existing discovery,
capture, package and acceptance guards remain authoritative.
"""

from __future__ import annotations

import argparse
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import time

if __package__:
    from .sync_release import BACKEND, FRONTEND, GitHub, SyncError, checked_sha
else:
    from sync_release import BACKEND, FRONTEND, GitHub, SyncError, checked_sha

COOLDOWN_SECONDS = 6 * 60 * 60
SOURCE_SETTLE_SECONDS = 15 * 60


def _without_docs_refs(value):
    if isinstance(value, dict):
        return {
            key: _without_docs_refs(item)
            for key, item in value.items()
            if key != "docs_ref"
        }
    if isinstance(value, list):
        return [_without_docs_refs(item) for item in value]
    return value


def candidate_key(selection: dict) -> str:
    """Identify pending inputs, not a release/version-only docs commit."""
    channels = selection.get("channels")
    metadata = selection.get("docs_versions")
    if (
        type(selection.get("schema_version")) is not int
        or selection.get("schema_version") != 1
        or not isinstance(channels, dict)
        or not channels
        or set(channels) - {"release", "dev"}
        or not isinstance(metadata, dict)
    ):
        raise ValueError("A nonempty trusted media selection is required.")
    # Current sources, capture fingerprints, authored hashes and prose choices
    # matter. The separately enforced master lease must not turn a version-only
    # commit into another expensive retry of identical pending capture inputs.
    payload = {
        "schema_version": 1,
        "channels": channels,
        "docs_versions": _without_docs_refs(metadata),
    }
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(encoded.encode()).hexdigest()


def decide(
    selection: dict,
    receipt: dict | None,
    *,
    event: str,
    force: bool = False,
    now: int,
) -> dict:
    if selection.get("channels") == {}:
        return {"capture": False, "key": "", "reason": "No changed media inputs."}
    key = candidate_key(selection)
    result = {"capture": True, "key": key, "reason": "Changed media inputs need capture."}
    if event != "schedule" or force:
        result["reason"] = "Explicit trigger bypasses the scheduled retry cooldown."
        return result
    if not isinstance(receipt, dict):
        return result
    attempted = receipt.get("attempted_at")
    if (
        type(receipt.get("schema_version")) is not int
        or receipt.get("schema_version") != 1
        or receipt.get("candidate") != key
        or type(attempted) is not int
        or attempted < 0
        or attempted > now
    ):
        return result
    retry_after = attempted + COOLDOWN_SECONDS
    if now < retry_after:
        return {
            "capture": False,
            "key": key,
            "retry_after": retry_after,
            "reason": "Unchanged pending inputs were already attempted; scheduled retry is cooling down.",
        }
    return result


def read_receipt(path: Path) -> dict | None:
    try:
        if path.is_symlink() or path.stat().st_size > 8192:
            return None
        value = json.loads(path.read_text())
    except (OSError, ValueError, UnicodeError):
        return None
    return value if isinstance(value, dict) else None


def source_ready_after(selection: dict, api: GitHub) -> int:
    """Use verified selected-commit dates to avoid capturing mid-push bursts.

    This is only a minimum commit-age check, not proof that a branch will stop
    changing. The existing exact-source acceptance lease remains mandatory.
    """
    ready = 0
    seen = set()
    for pair in selection["channels"].values():
        for component, repository in (("frontend", FRONTEND), ("backend", BACKEND)):
            sha = checked_sha(pair[component]["commit"], "Selected source")
            identity = (repository, sha)
            if identity in seen:
                continue
            seen.add(identity)
            commit = api.request(f"/repos/{repository}/commits/{sha}")
            try:
                if commit["sha"] != sha:
                    raise ValueError("Source identity mismatch")
                stamp = datetime.fromisoformat(commit["commit"]["committer"]["date"].replace("Z", "+00:00"))
                if stamp.tzinfo is None:
                    raise ValueError("Missing timezone")
                ready = max(ready, int(stamp.timestamp()) + SOURCE_SETTLE_SECONDS)
            except (KeyError, TypeError, ValueError, AttributeError, OverflowError):
                raise SyncError("Could not verify the selected source commit age.") from None
    return ready


def record_attempt(path: Path, key: str, now: int) -> bool:
    """Cache persistence is optional and must never follow a restored symlink."""
    try:
        if path.is_symlink() or any(parent.is_symlink() for parent in path.parents):
            return False
        if path.exists() and not path.is_file():
            return False
        path.parent.mkdir(parents=True, exist_ok=True)
        descriptor = os.open(
            path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | os.O_NOFOLLOW, 0o600
        )
        with os.fdopen(descriptor, "w") as stream:
            stream.write(json.dumps({
                "schema_version": 1, "candidate": key, "attempted_at": now,
            }, sort_keys=True) + "\n")
    except OSError:
        return False
    return True


def emit(values: dict) -> None:
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a") as stream:
            for key in ("key", "capture", "recorded"):
                if key in values:
                    value = values[key]
                    if isinstance(value, bool):
                        value = str(value).lower()
                    stream.write(f"{key}={value}\n")
    print(json.dumps(values, sort_keys=True))


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("identity", "decide"))
    parser.add_argument("--selection", type=Path, required=True)
    parser.add_argument("--receipt", type=Path)
    args = parser.parse_args(argv)
    selection = json.loads(args.selection.read_text())
    if args.command == "identity":
        emit({"key": candidate_key(selection)})
        return 0
    if args.receipt is None:
        parser.error("decide requires --receipt")
    now = int(time.time())
    event = os.environ.get("GITHUB_EVENT_NAME", "local")
    force = os.environ.get("FORCE", "false") == "true"
    decision = decide(
        selection,
        read_receipt(args.receipt),
        event=event,
        force=force,
        now=now,
    )
    if decision["capture"] and event in {"schedule", "push", "repository_dispatch"} and not force:
        try:
            ready = source_ready_after(selection, GitHub(os.environ.get("GITHUB_TOKEN")))
            if ready > now:
                decision.update(capture=False, retry_after=ready,
                                reason="Recent app commits are settling; automatic capture waits until selected commits are at least 15 minutes old.")
        except SyncError:
            decision.update(capture=False,
                            reason="Selected source commit age could not be confirmed; automatic capture deferred without accepting media.")
    decision["recorded"] = bool(decision["capture"]) and record_attempt(
        args.receipt, decision["key"], now
    )
    emit(decision)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as stream:
            stream.write("\n## Capture retry decision\n\n" + decision["reason"] + "\n")
            if not decision["capture"] and decision.get("key"):
                stream.write("No accepted media changed. Use **Run workflow** for an immediate explicit retry; changed inputs bypass this cooldown.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
