"""Shared helpers for the MCP tool registrations.

The tool layer deliberately knows nothing about HTTP routes.  It only calls the
public methods exposed by :class:`OpenFicClient`, leaving API adaptation in the
client package.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def as_data(value: Any) -> Any:
    """Convert Pydantic models and collection-like values to MCP-safe JSON data."""
    if hasattr(value, "model_dump"):
        return value.model_dump(mode="json")
    if isinstance(value, Mapping):
        return {str(key): as_data(item) for key, item in value.items()}
    if isinstance(value, tuple | list):
        return [as_data(item) for item in value]
    return value


def bounded(value: int, *, name: str, minimum: int, maximum: int) -> int:
    """Validate an integer argument before it reaches the upstream API."""
    if not minimum <= value <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}.")
    return value


def non_empty(value: str, *, name: str, maximum: int = 200) -> str:
    """Validate short user supplied identifiers, titles, and search text."""
    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{name} must not be empty.")
    if len(normalized) > maximum:
        raise ValueError(f"{name} must be at most {maximum} characters.")
    return normalized


def write_scope_enabled(settings: Any, scope: str) -> bool:
    """Return whether one explicitly authorised write capability is enabled."""
    return not bool(getattr(settings, "read_only", True)) and scope in getattr(
        settings, "write_scope_set", frozenset()
    )


def ensure_writable(settings: Any, scope: str) -> None:
    """Defence in depth for write tools should they ever be registered by mistake."""
    if not write_scope_enabled(settings, scope):
        raise PermissionError(
            f"OpenFic MCP write scope '{scope}' is disabled. Set OPENFIC_MCP_READ_ONLY=false, "
            f"include '{scope}' in OPENFIC_MCP_WRITE_SCOPES, and restart."
        )


def require_delete_confirmation(confirm: bool) -> None:
    """Require an explicit per-call acknowledgement for irreversible deletion."""
    if confirm is not True:
        raise ValueError("Deletion is irreversible. Set confirm=true to proceed.")


def field(value: Any, name: str) -> Any:
    """Read a field from a Pydantic model or a mapping returned by the client."""
    if isinstance(value, Mapping):
        return value.get(name)
    return getattr(value, name, None)
