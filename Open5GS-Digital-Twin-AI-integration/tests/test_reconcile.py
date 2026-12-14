from datetime import datetime, timezone
from pathlib import Path
import unittest

from open5gs_digital_twin import (
    DesiredComponent,
    ComponentKind,
    ComponentStatus,
    DriftKind,
    ObservedComponent,
    compare_components,
    load_desired_components,
)


class CompareComponentsTests(unittest.TestCase):
    def observed(self, name: str, status: ComponentStatus):
        return ObservedComponent(
            name=name,
            status=status,
            observed_at=datetime.now(timezone.utc),
            source="unit-test",
        )

    def test_matching_state_has_no_drift(self):
        result = compare_components(
            [DesiredComponent("amf", ComponentKind.CORE_FUNCTION)],
            [self.observed("amf", ComponentStatus.RUNNING)],
        )

        self.assertEqual(result, ())

    def test_reports_missing_unexpected_and_mismatched_components(self):
        result = compare_components(
            [
                DesiredComponent("amf", ComponentKind.CORE_FUNCTION),
                DesiredComponent("smf", ComponentKind.CORE_FUNCTION),
            ],
            [
                self.observed("upf", ComponentStatus.RUNNING),
                self.observed("smf", ComponentStatus.FAILED),
            ],
        )

        self.assertEqual(
            [(drift.name, drift.kind) for drift in result],
            [
                ("amf", DriftKind.MISSING),
                ("smf", DriftKind.STATUS_MISMATCH),
                ("upf", DriftKind.UNEXPECTED),
            ],
        )

    def test_rejects_naive_observation_timestamps(self):
        with self.assertRaisesRegex(ValueError, "timezone-aware"):
            ObservedComponent(
                name="amf",
                status=ComponentStatus.RUNNING,
                observed_at=datetime(2026, 12, 14),
                source="unit-test",
            )

    def test_rejects_duplicate_names(self):
        with self.assertRaisesRegex(ValueError, "duplicate desired"):
            compare_components(
                [
                    DesiredComponent("amf", ComponentKind.CORE_FUNCTION),
                    DesiredComponent("amf", ComponentKind.CORE_FUNCTION),
                ],
                [],
            )

    def test_loads_template_network_slicing_profile(self):
        profile_path = (
            Path(__file__).parents[1] / "configs" / "network-slicing.json"
        )
        integration_root = Path(__file__).parents[1]

        components = load_desired_components(profile_path)
        by_name = {component.name: component for component in components}

        self.assertEqual(len(components), 17)
        self.assertEqual(by_name["smf1"].dependencies, ("nrf", "upf1"))
        self.assertEqual(by_name["smf2"].dependencies, ("nrf", "upf2"))
        self.assertEqual(
            by_name["ue1"].config_path, "configs/network-slicing/ue1.yaml"
        )
        self.assertTrue(
            (
                integration_root
                / "compose-files"
                / "network-slicing"
                / "docker-compose.yaml"
            ).is_file()
        )
        self.assertTrue(
            all(
                (integration_root / component.config_path).is_file()
                for component in components
                if component.config_path is not None
            )
        )
        self.assertTrue(
            (integration_root / "build-files" / "open5gs.env").is_file()
        )
        self.assertTrue((integration_root / "docs" / "ueransim.md").is_file())


if __name__ == "__main__":
    unittest.main()
