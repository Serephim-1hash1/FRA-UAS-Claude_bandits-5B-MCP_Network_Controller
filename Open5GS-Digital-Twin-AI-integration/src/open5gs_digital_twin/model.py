"""Core state types shared by collectors, the twin, and control adapters."""

from dataclasses import dataclass
from datetime import datetime
from enum import StrEnum


class ComponentStatus(StrEnum):
    RUNNING = "running"
    STOPPED = "stopped"
    FAILED = "failed"
    UNKNOWN = "unknown"


class ComponentKind(StrEnum):
    CORE_FUNCTION = "core_function"
    DATABASE = "database"
    RAN = "ran"
    UE = "ue"
    MANAGEMENT = "management"


class DriftKind(StrEnum):
    MISSING = "missing"
    UNEXPECTED = "unexpected"
    STATUS_MISMATCH = "status_mismatch"


@dataclass(frozen=True)
class DesiredComponent:
    name: str
    kind: ComponentKind
    config_path: str | None = None
    dependencies: tuple[str, ...] = ()
    status: ComponentStatus = ComponentStatus.RUNNING


@dataclass(frozen=True)
class ObservedComponent:
    name: str
    status: ComponentStatus
    observed_at: datetime
    source: str

    def __post_init__(self) -> None:
        if self.observed_at.tzinfo is None or self.observed_at.utcoffset() is None:
            raise ValueError("observed_at must be timezone-aware")
        if not self.source.strip():
            raise ValueError("source must not be empty")


@dataclass(frozen=True)
class Drift:
    name: str
    kind: DriftKind
    desired_status: ComponentStatus | None
    observed_status: ComponentStatus | None
