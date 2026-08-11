"""Character read tools and guarded create/update operations."""

from __future__ import annotations

from typing import Any

from ._common import (
    as_data,
    bounded,
    ensure_writable,
    non_empty,
    require_delete_confirmation,
    write_scope_enabled,
)

_MAX_DESCRIPTION = 100_000


def _limit(response: dict[str, Any], max_results: int) -> dict[str, Any]:
    bounded(max_results, name="max_results", minimum=1, maximum=100)
    results = response.get("results")
    if not isinstance(results, list):
        return response
    limited = dict(response)
    limited["results"] = results[:max_results]
    limited["results_truncated"] = len(results) > max_results
    return limited


def register_character_tools(mcp: Any, client: Any, settings: Any) -> None:
    """Register the intentionally non-destructive character capability."""

    @mcp.tool(name="list_characters", description="List characters in an OpenFic project.")
    async def list_characters(project_id: str) -> dict[str, Any]:
        return as_data(await client.list_characters(non_empty(project_id, name="project_id")))

    @mcp.tool(name="get_character", description="Get a character including its description.")
    async def get_character(character_id: str) -> dict[str, Any]:
        return as_data(await client.get_character(non_empty(character_id, name="character_id")))

    @mcp.tool(name="search_characters", description="Search character names and descriptions.")
    async def search_characters(
        project_id: str, query: str, max_results: int = 20
    ) -> dict[str, Any]:
        response = as_data(
            await client.search_characters(
                non_empty(project_id, name="project_id"),
                non_empty(query, name="query", maximum=500),
            )
        )
        return _limit(response, max_results)

    if not write_scope_enabled(settings, "characters"):
        return

    @mcp.tool(name="create_character", description="Create a character in an OpenFic project.")
    async def create_character(
        project_id: str, name: str, description: str = ""
    ) -> dict[str, Any]:
        ensure_writable(settings, "characters")
        if len(description) > _MAX_DESCRIPTION:
            raise ValueError(f"description must be at most {_MAX_DESCRIPTION} characters.")
        return as_data(
            await client.create_character(
                non_empty(project_id, name="project_id"),
                name=non_empty(name, name="name"),
                description=description,
            )
        )

    @mcp.tool(name="update_character", description="Update explicitly supplied character fields.")
    async def update_character(
        character_id: str,
        name: str | None = None,
        description: str | None = None,
        is_favorited: bool | None = None,
    ) -> dict[str, Any]:
        ensure_writable(settings, "characters")
        if name is None and description is None and is_favorited is None:
            raise ValueError("Provide at least one character field to update.")
        if description is not None and len(description) > _MAX_DESCRIPTION:
            raise ValueError(f"description must be at most {_MAX_DESCRIPTION} characters.")
        return as_data(
            await client.update_character(
                non_empty(character_id, name="character_id"),
                name=non_empty(name, name="name") if name is not None else None,
                description=description,
                is_favorited=is_favorited,
            )
        )

    @mcp.tool(
        name="delete_character",
        description="Irreversibly delete one character. Requires confirm=true.",
    )
    async def delete_character(character_id: str, confirm: bool = False) -> dict[str, bool]:
        ensure_writable(settings, "characters")
        require_delete_confirmation(confirm)
        await client.delete_character(non_empty(character_id, name="character_id"))
        return {"deleted": True}
