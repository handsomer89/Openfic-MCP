"""Worldbook entry tools that deliberately exclude import and delete APIs."""

from __future__ import annotations

import asyncio
from typing import Any

from ._common import (
    as_data,
    bounded,
    ensure_writable,
    non_empty,
    require_delete_confirmation,
    write_scope_enabled,
)

_MAX_CONTENT = 500_000
_MAX_ENTRIES = 100


def _limit(response: dict[str, Any], max_results: int) -> dict[str, Any]:
    bounded(max_results, name="max_results", minimum=1, maximum=100)
    results = response.get("results")
    if not isinstance(results, list):
        return response
    limited = dict(response)
    limited["results"] = results[:max_results]
    limited["results_truncated"] = len(results) > max_results
    return limited


def register_worldbook_tools(mcp: Any, client: Any, settings: Any) -> None:
    """Register pure reads plus guarded entry creation and updates.

    The upstream "get project worldbook" endpoint is intentionally omitted: it
    creates a worldbook when one does not exist, which is not a read operation.
    """

    @mcp.tool(name="get_worldbook", description="Get a worldbook by its ID.")
    async def get_worldbook(world_info_id: str) -> dict[str, Any]:
        return as_data(await client.get_worldbook(non_empty(world_info_id, name="world_info_id")))

    @mcp.tool(
        name="read_project_worldbook",
        description=(
            "Read a project's configured worldbook and full entry contents without needing "
            "a world_info_id. It never creates a worldbook; configure the project mapping "
            "locally first."
        ),
    )
    async def read_project_worldbook(
        project_id: str, max_entries: int = _MAX_ENTRIES, max_content_chars: int = _MAX_CONTENT
    ) -> dict[str, Any]:
        project_id = non_empty(project_id, name="project_id")
        bounded(max_entries, name="max_entries", minimum=1, maximum=_MAX_ENTRIES)
        bounded(max_content_chars, name="max_content_chars", minimum=1, maximum=_MAX_CONTENT)
        world_info_id = settings.project_worldbook_map.get(project_id)
        if world_info_id is None:
            raise ValueError(
                "No worldbook is configured for this project. Add the project-to-worldbook "
                "mapping to OPENFIC_PROJECT_WORLDBOOKS and restart OpenFic MCP."
            )
        worldbook, entry_list = await asyncio.gather(
            client.get_worldbook(world_info_id), client.list_worldbook_entries(world_info_id)
        )
        briefs = entry_list.items[:max_entries]
        entries = await asyncio.gather(*(client.get_worldbook_entry(item.id) for item in briefs))
        data = as_data(entries)
        for entry in data:
            content = entry.get("content")
            if isinstance(content, str) and len(content) > max_content_chars:
                entry["content"] = content[:max_content_chars]
                entry["content_truncated"] = True
                entry["content_total_chars"] = len(content)
        return {
            "worldbook": as_data(worldbook),
            "entries": data,
            "total_entries": entry_list.total,
            "entries_truncated": entry_list.total > len(briefs),
        }

    @mcp.tool(
        name="list_worldbook_entries",
        description="List worldbook entries without their content bodies.",
    )
    async def list_worldbook_entries(world_info_id: str) -> dict[str, Any]:
        return as_data(
            await client.list_worldbook_entries(non_empty(world_info_id, name="world_info_id"))
        )

    @mcp.tool(name="get_worldbook_entry", description="Get a worldbook entry including content.")
    async def get_worldbook_entry(entry_id: str) -> dict[str, Any]:
        return as_data(await client.get_worldbook_entry(non_empty(entry_id, name="entry_id")))

    @mcp.tool(name="search_worldbook_entries", description="Search entries in a worldbook.")
    async def search_worldbook_entries(
        world_info_id: str, query: str, max_results: int = 20
    ) -> dict[str, Any]:
        response = as_data(
            await client.search_worldbook_entries(
                non_empty(world_info_id, name="world_info_id"),
                non_empty(query, name="query", maximum=500),
            )
        )
        return _limit(response, max_results)

    if not write_scope_enabled(settings, "worldbooks"):
        return

    @mcp.tool(name="create_worldbook_entry", description="Create a worldbook entry.")
    async def create_worldbook_entry(
        world_info_id: str,
        name: str,
        content: str = "",
        token_count: int = 0,
        is_enabled: bool = True,
    ) -> dict[str, Any]:
        ensure_writable(settings, "worldbooks")
        bounded(token_count, name="token_count", minimum=0, maximum=10_000_000)
        if len(content) > _MAX_CONTENT:
            raise ValueError(f"content must be at most {_MAX_CONTENT} characters.")
        return as_data(
            await client.create_worldbook_entry(
                non_empty(world_info_id, name="world_info_id"),
                name=non_empty(name, name="name"),
                content=content,
                token_count=token_count,
                is_enabled=is_enabled,
            )
        )

    @mcp.tool(
        name="update_worldbook_entry",
        description="Update explicitly supplied worldbook entry fields.",
    )
    async def update_worldbook_entry(
        entry_id: str,
        name: str | None = None,
        content: str | None = None,
        token_count: int | None = None,
        is_enabled: bool | None = None,
    ) -> dict[str, Any]:
        ensure_writable(settings, "worldbooks")
        if name is None and content is None and token_count is None and is_enabled is None:
            raise ValueError("Provide at least one worldbook entry field to update.")
        if content is not None and len(content) > _MAX_CONTENT:
            raise ValueError(f"content must be at most {_MAX_CONTENT} characters.")
        if token_count is not None:
            bounded(token_count, name="token_count", minimum=0, maximum=10_000_000)
        return as_data(
            await client.update_worldbook_entry(
                non_empty(entry_id, name="entry_id"),
                name=non_empty(name, name="name") if name is not None else None,
                content=content,
                token_count=token_count,
                is_enabled=is_enabled,
            )
        )

    @mcp.tool(
        name="delete_worldbook_entry",
        description="Irreversibly delete one worldbook entry. Requires confirm=true.",
    )
    async def delete_worldbook_entry(entry_id: str, confirm: bool = False) -> dict[str, bool]:
        ensure_writable(settings, "worldbooks")
        require_delete_confirmation(confirm)
        await client.delete_worldbook_entry(non_empty(entry_id, name="entry_id"))
        return {"deleted": True}
