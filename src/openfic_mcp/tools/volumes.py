"""Volume MCP tools backed by the typed OpenFic client."""

from __future__ import annotations

from typing import Any

from ._common import as_data, ensure_writable, non_empty, write_scope_enabled


def register_volume_tools(mcp: Any, client: Any, settings: Any) -> None:
    """Register volume read tools and guarded writes."""

    @mcp.tool(
        name="list_volumes",
        description="List volumes of an OpenFic project in display order.",
    )
    async def list_volumes(project_id: str) -> list[dict[str, Any]]:
        return as_data(await client.list_volumes(non_empty(project_id, name="project_id")))

    @mcp.tool(name="get_volume", description="Get details of a single OpenFic volume.")
    async def get_volume(volume_id: str) -> dict[str, Any]:
        return as_data(await client.get_volume(non_empty(volume_id, name="volume_id")))

    if not write_scope_enabled(settings, "volumes"):
        return

    @mcp.tool(name="create_volume", description="Create a volume at the end of an OpenFic project.")
    async def create_volume(
        project_id: str, title: str, description: str | None = None
    ) -> dict[str, Any]:
        ensure_writable(settings, "volumes")
        project_id = non_empty(project_id, name="project_id")
        # Existence is checked before the mutation to produce a clear 404 and
        # avoid an ambiguous create request when an upstream is restarting.
        await client.get_project(project_id)
        return as_data(
            await client.create_volume(
                project_id,
                title=non_empty(title, name="title"),
                description=description,
            )
        )

    @mcp.tool(
        name="update_volume",
        description="Update explicitly supplied volume title or description.",
    )
    async def update_volume(
        volume_id: str, title: str | None = None, description: str | None = None
    ) -> dict[str, Any]:
        ensure_writable(settings, "volumes")
        if title is None and description is None:
            raise ValueError("Provide title and/or description to update a volume.")
        return as_data(
            await client.update_volume(
                non_empty(volume_id, name="volume_id"),
                title=non_empty(title, name="title") if title is not None else None,
                description=description,
            )
        )
