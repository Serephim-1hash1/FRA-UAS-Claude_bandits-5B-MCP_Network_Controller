import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from open5gs_digital_twin import (
    ComponentKind,
    ComponentStatus,
    DesiredComponent,
)
from open5gs_digital_twin.compose_observer import collect_compose_state


class ComposeObserverTests(unittest.TestCase):
    def setUp(self):
        self.desired = (
            DesiredComponent("amf", ComponentKind.CORE_FUNCTION),
            DesiredComponent("upf1", ComponentKind.CORE_FUNCTION),
        )

    @patch("open5gs_digital_twin.compose_observer.subprocess.run")
    def test_reads_compose_state_and_omits_services_not_returned(self, run):
        run.return_value = subprocess.CompletedProcess(
            args=[],
            returncode=0,
            stdout="\n".join(
                [
                    json.dumps(
                        {
                            "Service": "amf",
                            "State": "running",
                            "Health": "",
                            "ExitCode": 0,
                        }
                    ),
                    json.dumps(
                        {
                            "Service": "upf1",
                            "State": "exited",
                            "Health": "",
                            "ExitCode": 1,
                        }
                    ),
                ]
            ),
            stderr="",
        )

        observed = collect_compose_state(Path("C:/integration"), self.desired)

        self.assertEqual(
            [(item.name, item.status) for item in observed],
            [
                ("amf", ComponentStatus.RUNNING),
                ("upf1", ComponentStatus.FAILED),
            ],
        )
        self.assertTrue(all(item.source == "docker-compose-ps" for item in observed))
        run.assert_called_once_with(
            [
                "docker",
                "compose",
                "--env-file",
                "build-files/open5gs.env",
                "-f",
                "compose-files/network-slicing/docker-compose.yaml",
                "ps",
                "--all",
                "--format",
                "json",
            ],
            cwd=Path("C:/integration"),
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )

    @patch("open5gs_digital_twin.compose_observer.subprocess.run")
    def test_surfaces_compose_errors(self, run):
        run.return_value = subprocess.CompletedProcess(
            args=[], returncode=1, stdout="", stderr="Docker daemon unavailable"
        )

        with self.assertRaisesRegex(RuntimeError, "Docker daemon unavailable"):
            collect_compose_state(Path("C:/integration"), self.desired)

    @patch("open5gs_digital_twin.compose_observer.subprocess.run")
    def test_surfaces_invalid_compose_output(self, run):
        run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0, stdout="not-json", stderr=""
        )

        with self.assertRaisesRegex(RuntimeError, "Invalid Docker Compose JSON"):
            collect_compose_state(Path("C:/integration"), self.desired)


if __name__ == "__main__":
    unittest.main()
