"""Plan independently advancing application channels and immutable prose snapshots.

Only explicitly reviewed, previously accepted snapshots can supply stable prose.
Source ancestry is checked in both application repositories; sampling a newer
development branch never proves its documentation's feature applicability.
"""

from __future__ import annotations

import copy
import hashlib
import json
from pathlib import Path
import re
import subprocess

if __package__:
    from .sync_release import BACKEND, FRONTEND, SyncError, checked_sha, stable_version
else:
    from sync_release import BACKEND, FRONTEND, SyncError, checked_sha, stable_version

MAX_SNAPSHOTS = 64
HASH = re.compile(r"[0-9a-f]{64}\Z")
SNAPSHOT_KEYS = (
    "version", "source", "frontend_source", "docs_ref", "docs_hash", "release_eligible"
)


def docs_fingerprint(root: Path, ref: str | None = None) -> str:
    """Hash tracked authored pages and navigation, excluding generated media/state.

    Reading the index's tracked paths avoids accidentally accepting local capture
    output. File bytes are read from the trusted checkout used by discovery and
    revalidation, whose exact commit is independently leased by the caller.
    """
    try:
        command = ["git", "ls-files", "-z", "--", "docs", "mkdocs.yml"]
        if ref is not None:
            checked_sha(ref, "Authored documentation snapshot")
            command = [
                "git", "ls-tree", "-rz", "--name-only", ref, "--", "docs", "mkdocs.yml"
            ]
        listing = subprocess.check_output(command, cwd=root)
        paths = sorted(
            raw.decode("utf-8")
            for raw in listing.split(b"\0")
            if raw
            and (
                raw == b"mkdocs.yml"
                or (
                    raw.startswith(b"docs/") and raw.endswith(b".md")
                    and not raw.startswith(b"docs/assets/")
                )
            )
        )
        if not paths:
            raise SyncError("No tracked authored documentation was found.")
        content = {}
        for name in paths:
            if ref is not None:
                data = subprocess.check_output(
                    ["git", "show", f"{ref}:{name}"], cwd=root
                )
            else:
                path = root / name
                if path.is_symlink() or not path.is_file():
                    raise SyncError(
                        "Authored documentation must be regular tracked files."
                    )
                data = path.read_bytes()
            content[name] = hashlib.sha256(data).hexdigest()
    except (OSError, UnicodeError, subprocess.CalledProcessError):
        raise SyncError(
            "Cannot fingerprint the tracked documentation checkout."
        ) from None
    return hashlib.sha256(
        json.dumps(content, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def checked_snapshot(value: dict) -> dict:
    if not isinstance(value, dict) or set(value) != set(SNAPSHOT_KEYS):
        raise SyncError(
            "A prose snapshot must contain immutable identities and its release review flag."
        )
    result = {key: value[key] for key in SNAPSHOT_KEYS}
    result["version"] = stable_version(result["version"])
    for key in ("source", "frontend_source", "docs_ref"):
        checked_sha(result[key], "Prose snapshot " + key)
    if not isinstance(result["docs_hash"], str) or not HASH.fullmatch(result["docs_hash"]):
        raise SyncError("A prose snapshot needs its authored documentation digest.")
    if not isinstance(result["release_eligible"], bool):
        raise SyncError(
            "A prose snapshot needs an explicit boolean release review flag."
        )
    return result


def snapshots(metadata: dict) -> list[dict]:
    values = metadata.get("prose_snapshots", [])
    if not isinstance(values, list) or len(values) > MAX_SNAPSHOTS:
        raise SyncError("Prose snapshot history must be a bounded list.")
    result = [checked_snapshot(value) for value in values]
    identities = [tuple(value[key] for key in SNAPSHOT_KEYS) for value in result]
    if len(set(identities)) != len(identities):
        raise SyncError("Prose snapshot history contains duplicate entries.")
    return result


def validate_reviewed_snapshots(root: Path, metadata: dict, docs_head: str) -> None:
    """Bind release-eligible prose to content contained in this trusted checkout."""
    docs_head = checked_sha(docs_head, "Validated documentation source")
    for candidate in snapshots(metadata):
        if not candidate["release_eligible"]:
            continue
        try:
            comparison = subprocess.run(
                [
                    "git", "merge-base", "--is-ancestor",
                    candidate["docs_ref"], docs_head,
                ],
                cwd=root,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        except OSError:
            raise SyncError("Cannot verify reviewed documentation ancestry.") from None
        if comparison.returncode != 0:
            raise SyncError(
                "Reviewed prose is not contained in the validated documentation source."
            )
        if docs_fingerprint(root, candidate["docs_ref"]) != candidate["docs_hash"]:
            raise SyncError(
                "Reviewed prose content does not match its committed authored digest."
            )


def plan_development(metadata: dict, docs_head: str, docs_hash: str, pair: dict) -> dict:
    """Add a development snapshot only when authored content or app pins change."""
    history = snapshots(metadata)
    target = {
        "version": pair["backend"]["version"],
        "source": pair["backend"]["commit"],
        "frontend_source": pair["frontend"]["commit"],
        "docs_ref": checked_sha(docs_head, "Development documentation source"),
        "docs_hash": docs_hash,
        "release_eligible": False,
    }
    old = metadata.get("dev", {})
    if all(
        old.get(key) == target[key]
        for key in SNAPSHOT_KEYS if key not in {"docs_ref", "release_eligible"}
    ):
        target["docs_ref"] = checked_sha(
            old.get("docs_ref"), "Accepted development prose"
        )
    target = checked_snapshot(target)
    proposed = copy.deepcopy(metadata)
    proposed.setdefault("dev", {}).update(
        {key: value for key, value in target.items() if key != "release_eligible"}
    )
    proposed["dev"]["frontend_version"] = pair["frontend"]["version"]
    if target not in history:
        history.append(target)
    while len(history) > MAX_SNAPSHOTS:
        # Automatic sampling must not evict the only reviewed release baseline.
        disposable = next(
            (
                index for index, value in enumerate(history[:-1])
                if not value["release_eligible"]
            ),
            0,
        )
        del history[disposable]
    proposed["prose_snapshots"] = history
    return proposed


def is_ancestor(api, repository: str, ancestor: str, descendant: str) -> bool:
    checked_sha(ancestor, "Prose application source")
    checked_sha(descendant, "Released application source")
    if ancestor == descendant:
        return True
    comparison = api.request(f"/repos/{repository}/compare/{ancestor}...{descendant}")
    status = comparison.get("status")
    if status not in {"ahead", "identical", "behind", "diverged"}:
        raise SyncError("Application ancestry response has no recognized status.")
    return status in {"ahead", "identical"}


def check_release_progress(current: dict, pair: dict) -> None:
    for kind, version_key, source_key in (
        ("backend", "version", "source"),
        ("frontend", "frontend_version", "frontend_source"),
    ):
        previous_version = current.get(version_key)
        previous_source = current.get(source_key)
        if previous_version is None:
            continue
        before = stable_version(previous_version)
        after = stable_version(pair[kind]["version"])
        if tuple(map(int, after.split("."))) < tuple(map(int, before.split("."))):
            raise SyncError(
                f"The latest {kind} release is older than the documented release."
            )
        if after == before and previous_source != pair[kind]["commit"]:
            raise SyncError(
                f"The documented {kind} release tag moved; review its source."
            )


def plan_release(metadata: dict, pair: dict, api) -> dict:
    """Advance stable app pins using only accepted, source-compatible prose."""
    try:
        current = metadata["release"]
        checked_sha(current["docs_ref"], "Established stable prose")
        stable_version(current["version"])
        checked_sha(current["source"], "Established stable backend")
    except (KeyError, TypeError):
        raise SyncError(
            "Stable channel metadata has no established prose snapshot."
        ) from None
    check_release_progress(current, pair)
    chosen = None
    for candidate in reversed(snapshots(metadata)):
        if not candidate["release_eligible"]:
            continue
        if tuple(map(int, candidate["version"].split("."))) > tuple(
            map(int, pair["backend"]["version"].split("."))
        ):
            continue
        if is_ancestor(
            api, BACKEND, candidate["source"], pair["backend"]["commit"]
        ) and is_ancestor(
            api, FRONTEND, candidate["frontend_source"], pair["frontend"]["commit"]
        ):
            chosen = candidate
            break
    proposed = copy.deepcopy(metadata)
    target = proposed["release"]
    # Preserve the established provenance before updating the application label.
    if "prose_version" not in current:
        target["prose_version"] = current["version"]
        target["prose_source"] = current["source"]
        if current.get("frontend_source"):
            target["prose_frontend_source"] = current["frontend_source"]
    if chosen is not None:
        target.update(
            docs_ref=chosen["docs_ref"],
            docs_hash=chosen["docs_hash"],
            prose_version=chosen["version"],
            prose_source=chosen["source"],
            prose_frontend_source=chosen["frontend_source"],
            include_development=True,
        )
    target.update(
        version=pair["backend"]["version"],
        source=pair["backend"]["commit"],
        frontend_version=pair["frontend"]["version"],
        frontend_source=pair["frontend"]["commit"],
    )
    return proposed
