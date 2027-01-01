"""Keep generated documentation updates separate from untrusted inputs."""

from pathlib import Path
import unittest

import yaml


ROOT = Path(__file__).resolve().parents[1] / ".github"


def load(path):
    return yaml.load(path.read_text(), Loader=yaml.BaseLoader)


class WorkflowSecurityTests(unittest.TestCase):
    def test_external_steps_are_pinned_and_checkouts_do_not_keep_credentials(self):
        for path in (ROOT / "workflows").glob("*.y*ml"):
            for job in load(path)["jobs"].values():
                for step in job.get("steps", []):
                    action = step.get("uses")
                    if not action or action.startswith("./"):
                        continue
                    with self.subTest(file=path.name, action=action):
                        self.assertRegex(action, r"^[^@]+@[0-9a-f]{40}$")
                        if action.startswith("actions/checkout@"):
                            self.assertEqual(step.get("with", {}).get("persist-credentials"), "false")

    def test_release_build_does_not_restore_shared_package_caches(self):
        steps = load(ROOT / "workflows/publish-release.yml")["jobs"]["build"]["steps"]
        for step in steps:
            self.assertFalse(step.get("uses", "").startswith("actions/cache"))
            self.assertNotIn("cache", step.get("with", {}))

    def test_changelog_uses_guarded_action_outputs_not_shell_interpolation(self):
        job = load(ROOT / "workflows/sync_changelog.yml")["jobs"]["update-changelog"]
        self.assertIn("github.ref == 'refs/heads/master'", job.get("if", ""))
        self.assertIn("github.event.pull_request.merged == true", job.get("if", ""))
        steps = job["steps"]
        creation = next(step for step in steps if step.get("id") == "cpr")
        self.assertEqual(creation["with"]["add-paths"], "docs/changelog.md")
        for step in steps:
            self.assertNotIn("${{", step.get("run", ""))
        merge = next(step for step in steps if "gh pr merge" in step.get("run", ""))
        self.assertEqual(merge["env"]["PR_NUMBER"], "${{ steps.cpr.outputs.pull-request-number }}")
        self.assertEqual(merge["env"]["PR_HEAD"], "${{ steps.cpr.outputs.pull-request-head-sha }}")
        self.assertIn('gh pr merge "$PR_NUMBER"', merge["run"])
        self.assertIn('--match-head-commit "$PR_HEAD"', merge["run"])

    def test_dependabot_version_updates_allow_a_cooling_off_period(self):
        for entry in load(ROOT / "dependabot.yml")["updates"]:
            with self.subTest(ecosystem=entry["package-ecosystem"]):
                self.assertGreaterEqual(int(entry.get("cooldown", {}).get("default-days", 0)), 7)


if __name__ == "__main__":
    unittest.main()
