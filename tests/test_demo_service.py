"""A disposable embedded app may never clean up an unrelated container or path."""

import argparse
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import call, patch

SOURCE = (
    Path(__file__).resolve().parents[1] / "scripts/frontend-visuals/demo-service.py"
)
SPEC = importlib.util.spec_from_file_location("docs_demo_service", SOURCE)
demo = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(demo)


class DemoImageTests(unittest.TestCase):
    missing = subprocess.CompletedProcess([], 1, stderr="No such image")
    limited = subprocess.CompletedProcess(
        [],
        1,
        stderr="error from registry: retry-after: 785.708µs, allowed: 44000/minute",
    )
    ready = subprocess.CompletedProcess([], 0)

    @staticmethod
    def cached(reference):
        return subprocess.CompletedProcess([], 0, stdout=json.dumps([reference]))

    def test_cached_pins_need_no_registry(self):
        for ref, responses in (
            (demo.IMAGE, [self.cached(demo.IMAGE)]),
            (demo.HUB_IMAGE, [self.missing, self.cached(demo.HUB_IMAGE)]),
        ):
            with (
                self.subTest(ref=ref),
                patch.object(demo, "docker", side_effect=responses) as docker,
            ):
                self.assertEqual(demo.ensure_image(), ref)
                self.assertTrue(
                    all(
                        c.args[:2] == ("image", "inspect")
                        for c in docker.call_args_list
                    )
                )
                self.assertEqual(docker.call_args.args[-1], ref)

    @patch("time.sleep")
    def test_throttle_uses_same_digest_on_hub_and_runs_it_once(self, sleep):
        hub = "docker.io/linuxserver/sonarr@" + demo.IMAGE.split("@")[1]
        installed = self.cached(hub.removeprefix("docker.io/"))
        responses = [
            self.missing,
            self.missing,
            self.limited,
            self.ready,
            installed,
            subprocess.CompletedProcess([], 0, stdout="b" * 64),
            subprocess.CompletedProcess(
                [],
                0,
                stdout=json.dumps(
                    {
                        "appName": "Sonarr",
                        "version": demo.SONARR_VERSION,
                    }
                ),
            ),
        ]
        with (
            tempfile.TemporaryDirectory() as directory,
            patch.object(demo, "docker", side_effect=responses) as docker,
            patch("builtins.print"),
        ):
            state = Path(directory) / "state.json"
            demo.start(
                argparse.Namespace(state=state, network_container=None, port=18989)
            )
            saved = json.loads(state.read_text())
            self.assertEqual(saved["image"], demo.IMAGE)
            self.assertEqual(saved["run_image"], hub)
        self.assertEqual(
            docker.call_args_list[2:4],
            [
                call("pull", demo.IMAGE, check=False),
                call("pull", hub, check=False),
            ],
        )
        self.assertEqual(docker.call_args_list[4].args[-1], hub)
        runs = [c.args for c in docker.call_args_list if c.args[0] == "run"]
        self.assertEqual(len(runs), 1)
        self.assertIn("--pull=never", runs[0])
        self.assertEqual(runs[0][-1], hub)
        sleep.assert_not_called()

    @patch("time.sleep")
    def test_both_throttled_then_primary_recovers(self, sleep):
        responses = [
            self.missing,
            self.missing,
            self.limited,
            subprocess.CompletedProcess([], 1, stderr="429 Too Many Requests"),
            self.ready,
            self.cached(demo.IMAGE),
        ]
        with patch.object(demo, "docker", side_effect=responses) as docker:
            self.assertEqual(demo.ensure_image(), demo.IMAGE)
        self.assertEqual(
            docker.call_args_list[-2], call("pull", demo.IMAGE, check=False)
        )
        sleep.assert_called_once_with(5)

    @patch("time.sleep")
    def test_persistent_throttle_is_bounded(self, sleep):
        responses = [self.missing, self.missing] + [self.limited] * 8
        with patch.object(demo, "docker", side_effect=responses) as docker:
            with self.assertRaisesRegex(RuntimeError, "both registries throttled"):
                demo.ensure_image()
        self.assertEqual(
            docker.call_args_list[2:],
            [
                call("pull", demo.IMAGE, check=False),
                call("pull", demo.HUB_IMAGE, check=False),
            ]
            * 4,
        )
        self.assertEqual(sleep.call_args_list, [call(5), call(15), call(45)])

    @patch("time.sleep")
    def test_other_pull_errors_fail_without_retry(self, sleep):
        denied = subprocess.CompletedProcess([], 1, stderr="denied: unauthorized")
        for pulls in ([denied], [self.limited, denied]):
            responses = [self.missing, self.missing, *pulls]
            with (
                self.subTest(attempts=len(pulls)),
                patch.object(demo, "docker", side_effect=responses) as docker,
            ):
                with self.assertRaisesRegex(
                    RuntimeError, "Sonarr image pull failed.*denied"
                ):
                    demo.ensure_image()
                self.assertEqual(docker.call_count, len(responses))
        sleep.assert_not_called()

    def test_missing_or_wrong_digest_after_pull_is_fatal(self):
        for observation in (
            self.missing,
            self.cached(demo.IMAGE),
            self.cached("linuxserver/sonarr@sha256:" + "f" * 64),
        ):
            responses = [
                self.missing,
                self.missing,
                self.limited,
                self.ready,
                observation,
            ]
            with (
                self.subTest(result=observation.stdout),
                patch.object(demo, "docker", side_effect=responses),
            ):
                with self.assertRaisesRegex(
                    RuntimeError, "cannot be inspected|does not match"
                ):
                    demo.ensure_image()


class DemoOwnershipTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="dumb-docs-sonarr-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / "config").mkdir()
        self.identity, self.container = "a" * 32, "b" * 64
        (self.root / ".docs-demo").write_text(self.identity)
        self.state = {
            "identity": self.identity,
            "container_id": self.container,
            "data_root": str(self.root),
        }
        self.record = {
            "Id": self.container,
            "Config": {"Labels": {demo.LABEL: self.identity}},
            "Mounts": [{"Type": "bind", "Source": str(self.root / "config")}],
        }

    def inspection(self, record=None):
        return subprocess.CompletedProcess(
            [], 0, stdout=json.dumps([record or self.record]), stderr=""
        )

    def test_forged_container_label_is_rejected_before_any_mutation(self):
        self.record["Config"]["Labels"][demo.LABEL] = "c" * 32
        with patch.object(demo, "docker", return_value=self.inspection()) as docker:
            with self.assertRaisesRegex(ValueError, "task label"):
                demo.validate_owned(self.state)
        self.assertEqual(
            [call.args for call in docker.call_args_list], [("inspect", self.container)]
        )
        self.assertTrue(self.root.is_dir())

    def test_wrong_mount_or_second_bind_cannot_authorize_cleanup(self):
        variants = [
            [{"Type": "bind", "Source": "/reserved-example/unrelated"}],
            self.record["Mounts"]
            + [{"Type": "bind", "Source": "/reserved-example/unrelated"}],
        ]
        for mounts in variants:
            with self.subTest(mounts=mounts):
                self.record["Mounts"] = mounts
                with patch.object(
                    demo, "docker", return_value=self.inspection()
                ) as docker:
                    with self.assertRaisesRegex(ValueError, "bind mounts"):
                        demo.validate_owned(self.state)
                    self.assertTrue(
                        all(call.args[0] == "inspect" for call in docker.call_args_list)
                    )

    def test_wrong_directory_marker_stops_before_docker_access(self):
        (self.root / ".docs-demo").write_text("different task")
        with patch.object(demo, "docker") as docker:
            with self.assertRaisesRegex(ValueError, "marker"):
                demo.validate_owned(self.state)
            docker.assert_not_called()

    def test_stop_uses_exact_validated_id_and_verifies_container_absence(self):
        state_directory = tempfile.TemporaryDirectory(prefix="dumb-docs-state-")
        self.addCleanup(state_directory.cleanup)
        state_path = Path(state_directory.name) / "private-state.json"
        state_path.write_text(json.dumps(self.state))
        absent = subprocess.CompletedProcess([], 1, stdout="", stderr="")
        responses = [
            self.inspection(),
            self.inspection(),
            subprocess.CompletedProcess([], 0),
            absent,
        ]
        with patch.object(demo, "docker", side_effect=responses) as docker:
            with patch("builtins.print"):
                demo.stop(state_path)
        self.assertIn(
            ("rm", "--force", "--volumes", self.container),
            [call.args for call in docker.call_args_list],
        )
        self.assertEqual(docker.call_args_list[-1].args, ("inspect", self.container))
        self.assertFalse(self.root.exists())


if __name__ == "__main__":
    unittest.main()
