"""MCP server assembly for the standalone OpenFic integration.

Only this module wires together configuration, the typed HTTP adapter, tools,
and resources.  Individual tools never construct URLs or access configuration
secrets directly.
"""

from __future__ import annotations

import inspect
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from mcp.server.mcpserver import MCPServer

from .config import Settings, get_settings
from .resources import register_resources
from .tools import (
    register_chapter_tools,
    register_character_tools,
    register_note_tools,
    register_project_tools,
    register_summary_tools,
    register_system_tools,
    register_volume_tools,
    register_worldbook_tools,
)


def create_server(
    *, settings: Settings | None = None, client: Any | None = None
) -> MCPServer:
    """Build the MCP server, optionally injecting settings/client for tests.

    The client is imported lazily so configuration-only commands and imports do
    not require any network connection or create an HTTP pool.
    """
    settings = settings or get_settings()
    if client is None:
        from .client import OpenFicClient

        client = OpenFicClient(settings)

    @asynccontextmanager
    async def lifespan(_: MCPServer) -> AsyncIterator[dict[str, Any]]:
        """Release the client's persistent HTTP pool on server shutdown."""
        try:
            yield {}
        finally:
            close = getattr(client, "aclose", None)
            if close is not None:
                result = close()
                if inspect.isawaitable(result):
                    await result

    server = MCPServer(
        "OpenFic",
        instructions=(
            "Access a local OpenFic instance. Read tools are always available; "
            "write tools appear only when explicitly enabled by the local user."
        ),
        lifespan=lifespan,
    )
    register_system_tools(server, client, settings)
    register_project_tools(server, client, settings)
    register_volume_tools(server, client, settings)
    register_chapter_tools(server, client, settings)
    register_summary_tools(server, client, settings)
    register_character_tools(server, client, settings)
    register_note_tools(server, client, settings)
    register_worldbook_tools(server, client, settings)
    register_resources(server, client)
    return server


def run_server() -> None:
    """Run the configured local transport (stdio by default)."""
    settings = get_settings()
    server = create_server(settings=settings)
    if settings.transport == "stdio":
        server.run(transport="stdio")
        return

    # Streamable HTTP remains loopback-only via Settings.
    server.run(
        transport="streamable-http", host=settings.http_host, port=settings.http_port
    )
