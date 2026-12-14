import asyncio
import unittest

from open5gs_digital_twin.mcp_server import mcp


class McpServerTests(unittest.TestCase):
    def test_exposes_only_read_only_observation_tools(self):
        tools = asyncio.run(mcp.list_tools())

        self.assertEqual(
            {tool.name for tool in tools},
            {"get_expected_topology", "get_runtime_health"},
        )

    def test_expected_topology_tool_returns_scenario_profile(self):
        _, structured_content = asyncio.run(
            mcp.call_tool("get_expected_topology", {})
        )

        self.assertEqual(structured_content["scenario"], "network-slicing")
        self.assertTrue(structured_content["compose_file_exists"])
        self.assertEqual(len(structured_content["components"]), 17)
        self.assertEqual(
            {component["name"] for component in structured_content["components"]},
            {
                "db",
                "nrf",
                "ausf",
                "udm",
                "udr",
                "nssf",
                "bsf",
                "pcf",
                "amf",
                "smf1",
                "smf2",
                "upf1",
                "upf2",
                "gnb",
                "ue1",
                "ue2",
                "webui",
            },
        )


if __name__ == "__main__":
    unittest.main()
