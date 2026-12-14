"""Read-only Docker Compose observation for the selected lab scenario."""

import json
import subprocess
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .model import ComponentStatus, DesiredComponent, ObservedComponent


def collect_compose_state(
    project_root: Path,
    desired_components: tuple[DesiredComponent, ...],
    timeout_seconds: int = 10,
) -> tuple[ObservedComponent, ...]:
    """Read container state using a fixed, read-only Docker Compose command."""
    command = [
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
    ]
    try:
        result = subprocess.run(
            command,
            cwd=project_root,
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout_seconds,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired) as error:
        raise RuntimeError(f"Unable to query Docker Compose: {error}") from error

    if result.returncode != 0:
        detail = result.stderr.strip() or "no error details returned"
        raise RuntimeError(f"Docker Compose status query failed: {detail}")

    containers = _parse_compose_json(result.stdout)
    by_service: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for container in containers:
        service = container.get("Service")
        if isinstance(service, str) and service:
            by_service[service].append(container)

    observed_at = datetime.now(timezone.utc)
    observations: list[ObservedComponent] = []
    for component in desired_components:
        states = by_service.get(component.name, [])
        if not states:
            continue
        observations.append(
            ObservedComponent(
                name=component.name,
                status=_aggregate_status(states),
                observed_at=observed_at,
                source="docker-compose-ps",
            )
        )

    return tuple(observations)


def _parse_compose_json(output: str) -> list[dict[str, Any]]:
    containers: list[dict[str, Any]] = []
    for line_number, line in enumerate(output.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            item: Any = json.loads(line)
        except json.JSONDecodeError as error:
            raise RuntimeError(
                f"Invalid Docker Compose JSON on output line {line_number}"
            ) from error
        if not isinstance(item, dict):
            raise RuntimeError(
                f"Invalid Docker Compose record on output line {line_number}"
            )
        containers.append(item)
    return containers


def _aggregate_status(containers: list[dict[str, Any]]) -> ComponentStatus:
    states = [container.get("State") for container in containers]
    healths = [container.get("Health") for container in containers]
    if any(state in {"restarting", "dead", "removing"} for state in states):
        return ComponentStatus.FAILED
    if "unhealthy" in healths:
        return ComponentStatus.FAILED
    if all(state == "running" for state in states):
        return ComponentStatus.RUNNING
    if all(state in {"exited", "stopped"} for state in states):
        if any(
            isinstance(container.get("ExitCode"), int)
            and container["ExitCode"] != 0
            for container in containers
        ):
            return ComponentStatus.FAILED
        return ComponentStatus.STOPPED
    return ComponentStatus.UNKNOWN


def project_root_from_module() -> Path:
    """Return the standalone integration directory."""
    return Path(__file__).resolve().parents[2]
