"""Read-only MCP tools exposing the Open5GS digital-twin baseline."""

from datetime import datetime, timezone
from typing import Any

from mcp.server.fastmcp import FastMCP

from .compose_observer import collect_compose_state, project_root_from_module
from .model import DesiredComponent
from .profile import load_desired_components


mcp = FastMCP("Open5GS Digital Twin")


def _load_profile() -> tuple[DesiredComponent, ...]:
    profile_path = project_root_from_module() / "configs" / "network-slicing.json"
    return load_desired_components(profile_path)


@mcp.tool()
def get_expected_topology() -> dict[str, Any]:
    """Return configured services, dependencies, and config paths for network slicing."""
    root = project_root_from_module()
    components = _load_profile()
    return {
        "scenario": "network-slicing",
        "compose_file": "compose-files/network-slicing/docker-compose.yaml",
        "components": [
            {
                "name": component.name,
                "kind": component.kind.value,
                "desired_status": component.status.value,
                "depends_on": list(component.dependencies),
                "config": component.config_path,
            }
            for component in components
        ],
        "compose_file_exists": (
            root / "compose-files" / "network-slicing" / "docker-compose.yaml"
        ).is_file(),
    }


@mcp.tool()
def get_runtime_health() -> dict[str, Any]:
    """Read Docker Compose container state; this tool does not change the lab."""
    root = project_root_from_module()
    desired = _load_profile()
    observed = collect_compose_state(root, desired)
    observed_by_name = {component.name: component for component in observed}
    collected_at = datetime.now(timezone.utc).isoformat()

    components = []
    for component in desired:
        actual = observed_by_name.get(component.name)
        components.append(
            {
                "name": component.name,
                "desired_status": component.status.value,
                "observed_status": actual.status.value if actual else "not_found",
                "observed_at": actual.observed_at.isoformat() if actual else None,
                "source": actual.source if actual else "docker-compose-ps",
            }
        )

    return {
        "scenario": "network-slicing",
        "collected_at": collected_at,
        "components": components,
        "summary": {
            "expected": len(desired),
            "reported": len(observed),
            "not_found": len(desired) - len(observed),
        },
        "read_only": True,
    }


def main() -> None:
    """Run the MCP server over stdio for local AI clients."""
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
