"""Domain errors exposed by the OpenFic HTTP adapter."""

from __future__ import annotations

from typing import Any


class OpenFicMcpError(Exception):
    """Base error for all expected OpenFic MCP failures."""


class ConfigurationError(OpenFicMcpError):
    """The MCP process was configured unsafely or invalidly."""


class OpenFicUnavailableError(OpenFicMcpError):
    """The local OpenFic HTTP service could not be reached."""


class OpenFicTimeoutError(OpenFicUnavailableError):
    """OpenFic did not respond within the configured timeout."""


class OpenFicApiError(OpenFicMcpError):
    """OpenFic returned an unsuccessful HTTP response."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        request_id: str | None = None,
        detail: Any = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.request_id = request_id
        self.detail = detail


class NotFoundError(OpenFicApiError):
    """The requested OpenFic resource does not exist."""


class ValidationError(OpenFicApiError):
    """OpenFic rejected the supplied request data."""


class ConflictError(OpenFicApiError):
    """The requested mutation conflicts with current server state."""


class IncompatibleOpenFicError(OpenFicMcpError):
    """The connected OpenFic API is outside the supported compatibility range."""


class ReadOnlyModeError(OpenFicMcpError):
    """A mutation was requested while the MCP server is in read-only mode."""
