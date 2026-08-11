"""System-level MCP tools."""

from __future__ import annotations

from typing import Any

from ._common import as_data


def register_system_tools(mcp: Any, client: Any, settings: Any) -> None:
    """Register health/compatibility discovery without exposing sensitive settings."""

    @mcp.tool(
        name="openfic_health",
        description="Check whether the local OpenFic API is available.",
    )
    async def openfic_health() -> dict[str, Any]:
        """Return the OpenFic API health response and safe MCP operating mode."""
        health = as_data(await client.health())
        compatibility = await client.compatibility()
        return {
            "openfic": health,
            "compatibility": {
                "status": str(compatibility.status),
                "openfic_version": compatibility.openfic_version,
                "message": compatibility.message,
                "read_allowed": compatibility.read_allowed,
                "write_allowed": compatibility.write_allowed,
            },
            "read_only": bool(getattr(settings, "read_only", True)),
        }
