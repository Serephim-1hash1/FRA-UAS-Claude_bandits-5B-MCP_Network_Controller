"""Deterministic comparison of intended and observed component state."""

from collections.abc import Iterable
from typing import Protocol

from .model import (
    DesiredComponent,
    Drift,
    DriftKind,
    ComponentStatus,
    ObservedComponent,
)


class _NamedComponentState(Protocol):
    name: str
    status: ComponentStatus


def compare_components(
    desired: Iterable[DesiredComponent],
    observed: Iterable[ObservedComponent],
) -> tuple[Drift, ...]:
    """Compare desired and observed components without treating missing as healthy."""
    desired_by_name = _index_by_name(desired, "desired")
    observed_by_name = _index_by_name(observed, "observed")
    drifts: list[Drift] = []

    for name in sorted(desired_by_name.keys() | observed_by_name.keys()):
        intended = desired_by_name.get(name)
        actual = observed_by_name.get(name)
        if intended is None:
            drifts.append(
                Drift(name, DriftKind.UNEXPECTED, None, actual.status)
            )
        elif actual is None:
            drifts.append(
                Drift(name, DriftKind.MISSING, intended.status, None)
            )
        elif intended.status != actual.status:
            drifts.append(
                Drift(
                    name,
                    DriftKind.STATUS_MISMATCH,
                    intended.status,
                    actual.status,
                )
            )

    return tuple(drifts)


def _index_by_name(
    items: Iterable[_NamedComponentState], label: str
) -> dict[str, _NamedComponentState]:
    indexed: dict[str, _NamedComponentState] = {}
    for item in items:
        if not item.name.strip():
            raise ValueError(f"{label} component name must not be empty")
        if item.name in indexed:
            raise ValueError(f"duplicate {label} component: {item.name}")
        indexed[item.name] = item
    return indexed
