"""Load and validate a JSON desired-state profile."""

import json
from pathlib import Path
from typing import Any

from .model import (
    ComponentKind,
    ComponentStatus,
    DesiredComponent,
)


def load_desired_components(profile_path: Path) -> tuple[DesiredComponent, ...]:
    """Load a deployment profile, rejecting malformed or inconsistent topology."""
    with profile_path.open(encoding="utf-8") as profile_file:
        profile: Any = json.load(profile_file)

    if not isinstance(profile, dict) or not isinstance(profile.get("services"), list):
        raise ValueError("profile must contain a services list")

    components: list[DesiredComponent] = []
    names: set[str] = set()
    for index, service in enumerate(profile["services"]):
        if not isinstance(service, dict):
            raise ValueError(f"services[{index}] must be an object")

        name = _required_string(service, "name", index)
        if name in names:
            raise ValueError(f"duplicate service name: {name}")
        names.add(name)

        try:
            kind = ComponentKind(_required_string(service, "kind", index))
            status_value = service.get("desired_status", ComponentStatus.RUNNING)
            if not isinstance(status_value, str):
                raise ValueError("desired_status must be a string")
            status = ComponentStatus(status_value)
        except ValueError as error:
            raise ValueError(f"invalid service definition at services[{index}]") from error

        dependencies = service.get("depends_on", [])
        if not isinstance(dependencies, list) or not all(
            isinstance(dependency, str) and dependency.strip()
            for dependency in dependencies
        ):
            raise ValueError(f"services[{index}].depends_on must be a list of names")
        if len(set(dependencies)) != len(dependencies) or name in dependencies:
            raise ValueError(
                f"services[{index}].depends_on contains a duplicate or self-reference"
            )

        config_path = service.get("config")
        if config_path is not None and (
            not isinstance(config_path, str) or not config_path.strip()
        ):
            raise ValueError(f"services[{index}].config must be a non-empty path")

        components.append(
            DesiredComponent(
                name=name,
                kind=kind,
                config_path=config_path,
                dependencies=tuple(dependencies),
                status=status,
            )
        )

    for component in components:
        unknown_dependencies = set(component.dependencies) - names
        if unknown_dependencies:
            missing = ", ".join(sorted(unknown_dependencies))
            raise ValueError(
                f"service {component.name} references unknown dependencies: {missing}"
            )

    return tuple(components)


def _required_string(service: dict[str, Any], key: str, index: int) -> str:
    value = service.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"services[{index}].{key} must be a non-empty string")
    return value
