"""The scheduled updater must reach validated acceptance without a manual gate."""

from pathlib import Path
import unittest

import yaml


class AutomaticDocsWorkflowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = Path(__file__).resolve().parents[1] / ".github/workflows/refresh-frontend-media.yml"
        cls.workflow = yaml.load(path.read_text(), Loader=yaml.BaseLoader)

    def test_source_polling_and_authored_changes_start_updates(self):
        events = self.workflow["on"]
        self.assertEqual(events["schedule"], [{"cron": "7,22,37,52 * * * *"}])
        self.assertIn("docs-source-update", events["repository_dispatch"]["types"])
        for path in ("docs/**", "mkdocs.yml", "docs-versions.json", "scripts/channel_sources.py"):
            self.assertIn(path, events["push"]["paths"])
        self.assertNotIn("pull_request_target", events)

    def test_historical_prose_is_available_only_in_trusted_jobs(self):
        for name in ("discover", "propose"):
            checkout = self.workflow["jobs"][name]["steps"][0]
            self.assertTrue(checkout["uses"].startswith("actions/checkout@"))
            self.assertEqual(checkout["with"]["ref"], "${{ github.sha }}")
            self.assertEqual(checkout["with"]["fetch-depth"], "0")
            self.assertEqual(checkout["with"]["persist-credentials"], "false")
        capture = str(self.workflow["jobs"]["capture"])
        self.assertNotIn("RELEASE_PLEASE_TOKEN", capture)
        self.assertNotIn("automate_frontend_media.py", capture)

    def test_complete_same_run_tree_is_bound_to_automatic_acceptance(self):
        proposal = self.workflow["jobs"]["propose"]
        self.assertIn("needs.capture.result == 'success'", proposal["if"])
        self.assertIn("needs.discover.outputs.changed == 'true'", proposal["if"])
        steps = proposal["steps"]
        candidate = next(step for step in steps if step.get("id") == "candidate")
        creation = next(step for step in steps if step.get("id") == "media_pr")
        acceptance = next(step for step in steps if "automate_frontend_media.py" in step.get("run", ""))
        self.assertLess(steps.index(candidate), steps.index(creation))
        self.assertLess(steps.index(creation), steps.index(acceptance))
        self.assertIn("git', 'write-tree'", candidate["run"])
        self.assertIn("git add -- docs-versions.json frontend-media.json", candidate["run"])
        self.assertEqual(acceptance["env"]["MEDIA_TREE"], "${{ steps.candidate.outputs.tree }}")
        self.assertEqual(acceptance["env"]["MEDIA_HEAD"], "${{ steps.media_pr.outputs.pull-request-head-sha }}")
        self.assertEqual(acceptance["env"]["MEDIA_BASE"], "${{ github.sha }}")
        self.assertIn("--selection selection/selection.json", acceptance["run"])
        self.assertIn("--expected-tree", acceptance["run"])
        self.assertIn("--expected-head", acceptance["run"])
        self.assertIn("--expected-base", acceptance["run"])
        self.assertNotIn("gh pr checkout", str(proposal))

    def test_superseded_checks_skip_before_source_builds(self):
        discover = self.workflow["jobs"]["discover"]
        steps = discover["steps"]
        current = next(step for step in steps if step.get("id") == "current")
        source = next(step for step in steps if step.get("id") == "sources")
        self.assertLess(steps.index(current), steps.index(source))
        self.assertIn("git/ref/heads/master", current["run"])
        self.assertEqual(source["if"], "steps.current.outputs.current == 'true'")

    def test_pr_action_cannot_leave_freshness_checks_with_shallow_history(self):
        steps = self.workflow["jobs"]["propose"]["steps"]
        creation = next(i for i, step in enumerate(steps) if step.get("id") == "media_pr")
        acceptance = next(i for i, step in enumerate(steps) if "automate_frontend_media.py" in step.get("run", ""))
        restorations = [step for step in steps[creation + 1:acceptance]
                        if step.get("uses", "").startswith("actions/checkout@")]
        self.assertEqual(len(restorations), 1)
        restoration = restorations[0]
        self.assertEqual(restoration["with"]["ref"], "${{ github.sha }}")
        self.assertEqual(restoration["with"]["fetch-depth"], "0")
        # Keep the trusted selection downloaded by this run; a default clean
        # checkout deletes it before the freshness check can run.
        self.assertEqual(restoration["with"]["clean"], "false")
        self.assertEqual(restoration["with"]["persist-credentials"], "false")


if __name__ == "__main__":
    unittest.main()
