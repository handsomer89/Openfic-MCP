"""OpenFic version compatibility policy for the HTTP adapter."""

from __future__ import annotations

import re
from dataclasses import dataclass
from enum import StrEnum


class CompatibilityStatus(StrEnum):
    VERIFIED = "verified"
    READ_ONLY = "read_only"
    INCOMPATIBLE = "incompatible"


@dataclass(frozen=True, slots=True)
class CompatibilityResult:
    status: CompatibilityStatus
    openfic_version: str
    message: str

    @property
    def read_allowed(self) -> bool:
        return self.status is not CompatibilityStatus.INCOMPATIBLE

    @property
    def write_allowed(self) -> bool:
        return self.status is CompatibilityStatus.VERIFIED


VERIFIED_OPENFIC_VERSIONS = frozenset({"0.9.2"})
# Some deployed OpenFic builds expose ``0.0.0`` from the health endpoint
# despite serving the 0.9-era public API.  Keep this explicit and read-only:
# it has been observed against the local HTTP contract, but is not verified
# for mutations.
READ_ONLY_OPENFIC_VERSIONS = frozenset({"0.0.0"})
_SEMVER = re.compile(
    r"^(?P<major>0|[1-9]\d*)\.(?P<minor>0|[1-9]\d*)\."
    r"(?P<patch>0|[1-9]\d*)(?:[-+].*)?$"
)


def evaluate_compatibility(version: str) -> CompatibilityResult:
    """Classify an upstream OpenFic version without optimistic write access."""
    normalized = version.strip().removeprefix("v")
    if normalized in VERIFIED_OPENFIC_VERSIONS:
        return CompatibilityResult(
            CompatibilityStatus.VERIFIED, normalized, "OpenFic version is verified."
        )
    if normalized in READ_ONLY_OPENFIC_VERSIONS:
        return CompatibilityResult(
            CompatibilityStatus.READ_ONLY,
            normalized,
            "OpenFic version is known for read-only access; write operations are disabled.",
        )
    matched = _SEMVER.fullmatch(normalized)
    if matched and (matched["major"], matched["minor"]) == ("0", "9"):
        return CompatibilityResult(
            CompatibilityStatus.READ_ONLY,
            normalized,
            "OpenFic patch version is unverified; read operations are allowed, "
            "but writes are disabled.",
        )
    if not matched:
        return CompatibilityResult(
            CompatibilityStatus.READ_ONLY,
            version,
            "OpenFic version could not be parsed; read operations are allowed, "
            "but writes are disabled.",
        )
    return CompatibilityResult(
        CompatibilityStatus.INCOMPATIBLE,
        normalized,
        "OpenFic version is outside the supported compatibility range.",
    )
