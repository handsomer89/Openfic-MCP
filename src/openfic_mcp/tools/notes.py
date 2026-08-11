"""Notes read tools and guarded, non-destructive note/category updates."""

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

_MAX_CONTENT = 500_000


def _limit(response: dict[str, Any], max_results: int) -> dict[str, Any]:
    bounded(max_results, name="max_results", minimum=1, maximum=100)
    results = response.get("results")
    if not isinstance(results, list):
        return response
    limited = dict(response)
    limited["results"] = results[:max_results]
    limited["results_truncated"] = len(results) > max_results
    return limited


def register_note_tools(mcp: Any, client: Any, settings: Any) -> None:
    """Register note reads and explicitly-confirmed, scoped mutations."""

    @mcp.tool(
        name="list_notes", description="Get a project's note/category tree without note bodies."
    )
    async def list_notes(project_id: str) -> dict[str, Any]:
        return as_data(await client.list_notes(non_empty(project_id, name="project_id")))

    @mcp.tool(name="get_note", description="Get a note including its content.")
    async def get_note(note_id: str) -> dict[str, Any]:
        return as_data(await client.get_note(non_empty(note_id, name="note_id")))

    @mcp.tool(name="search_notes", description="Search note contents and return matching lines.")
    async def search_notes(
        project_id: str, query: str, max_results: int = 20
    ) -> dict[str, Any]:
        response = as_data(
            await client.search_notes(
                non_empty(project_id, name="project_id"),
                non_empty(query, name="query", maximum=500),
            )
        )
        return _limit(response, max_results)

    if not write_scope_enabled(settings, "notes"):
        return

    @mcp.tool(
        name="create_note", description="Create a note in a project or optional note category."
    )
    async def create_note(
        project_id: str, title: str, content: str = "", category_id: str | None = None
    ) -> dict[str, Any]:
        ensure_writable(settings, "notes")
        if len(content) > _MAX_CONTENT:
            raise ValueError(f"content must be at most {_MAX_CONTENT} characters.")
        return as_data(
            await client.create_note(
                non_empty(project_id, name="project_id"),
                category_id=non_empty(category_id, name="category_id") if category_id else None,
                title=non_empty(title, name="title"),
                content=content,
            )
        )

    @mcp.tool(name="update_note", description="Update explicitly supplied note title or content.")
    async def update_note(
        note_id: str, title: str | None = None, content: str | None = None
    ) -> dict[str, Any]:
        ensure_writable(settings, "notes")
        if title is None and content is None:
            raise ValueError("Provide title and/or content to update a note.")
        if content is not None and len(content) > _MAX_CONTENT:
            raise ValueError(f"content must be at most {_MAX_CONTENT} characters.")
        return as_data(
            await client.update_note(
                non_empty(note_id, name="note_id"),
                title=non_empty(title, name="title") if title is not None else None,
                content=content,
            )
        )

    @mcp.tool(name="create_note_category", description="Create a note category in a project.")
    async def create_note_category(
        project_id: str, title: str, parent_id: str | None = None
    ) -> dict[str, Any]:
        ensure_writable(settings, "notes")
        return as_data(
            await client.create_note_category(
                non_empty(project_id, name="project_id"),
                title=non_empty(title, name="title"),
                parent_id=non_empty(parent_id, name="parent_id") if parent_id else None,
            )
        )

    @mcp.tool(name="update_note_category", description="Rename a note category.")
    async def update_note_category(category_id: str, title: str) -> dict[str, Any]:
        ensure_writable(settings, "notes")
        return as_data(
            await client.update_note_category(
                non_empty(category_id, name="category_id"), title=non_empty(title, name="title")
            )
        )

    @mcp.tool(
        name="delete_note", description="Irreversibly delete one note. Requires confirm=true."
    )
    async def delete_note(note_id: str, confirm: bool = False) -> dict[str, bool]:
        ensure_writable(settings, "notes")
        require_delete_confirmation(confirm)
        await client.delete_note(non_empty(note_id, name="note_id"))
        return {"deleted": True}

    @mcp.tool(
        name="delete_note_category",
        description="Irreversibly delete one note category. Requires confirm=true.",
    )
    async def delete_note_category(category_id: str, confirm: bool = False) -> dict[str, bool]:
        ensure_writable(settings, "notes")
        require_delete_confirmation(confirm)
        await client.delete_note_category(non_empty(category_id, name="category_id"))
        return {"deleted": True}
