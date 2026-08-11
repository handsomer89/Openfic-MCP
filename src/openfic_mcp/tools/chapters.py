"""Chapter MCP tools, including bounded body output and safe writes."""

from __future__ import annotations

from typing import Any

from ._common import (
    as_data,
    bounded,
    ensure_writable,
    field,
    non_empty,
    require_delete_confirmation,
    write_scope_enabled,
)

_MAX_CHAPTER_CONTENT = 500_000


def _truncate_chapter(chapter: dict[str, Any], max_chars: int | None) -> dict[str, Any]:
    if max_chars is None:
        return chapter
    bounded(max_chars, name="max_chars", minimum=0, maximum=_MAX_CHAPTER_CONTENT)
    content = chapter.get("content")
    if not isinstance(content, str) or len(content) <= max_chars:
        return chapter
    result = dict(chapter)
    result["content"] = content[:max_chars]
    result["content_truncated"] = True
    result["content_total_chars"] = len(content)
    return result


def _limit_search(response: dict[str, Any], max_results: int) -> dict[str, Any]:
    bounded(max_results, name="max_results", minimum=1, maximum=100)
    results = response.get("results")
    if not isinstance(results, list):
        return response
    result = dict(response)
    result["results"] = results[:max_results]
    result["results_truncated"] = len(results) > max_results
    return result


def register_chapter_tools(mcp: Any, client: Any, settings: Any) -> None:
    """Register chapter read/search tools and guarded write tools."""

    @mcp.tool(
        name="list_chapters",
        description="Get a project's volume/chapter outline without chapter bodies.",
    )
    async def list_chapters(project_id: str) -> dict[str, Any]:
        return as_data(await client.list_chapters(non_empty(project_id, name="project_id")))

    @mcp.tool(
        name="get_chapter",
        description="Get a chapter, optionally limiting returned body characters.",
    )
    async def get_chapter(chapter_id: str, max_chars: int | None = None) -> dict[str, Any]:
        chapter = as_data(await client.get_chapter(non_empty(chapter_id, name="chapter_id")))
        return _truncate_chapter(chapter, max_chars)

    @mcp.tool(
        name="search_chapters",
        description="Search chapter contents and return matching chapters and lines.",
    )
    async def search_chapters(
        project_id: str, query: str, max_results: int = 20
    ) -> dict[str, Any]:
        response = as_data(
            await client.search_chapters(
                non_empty(project_id, name="project_id"),
                non_empty(query, name="query", maximum=500),
            )
        )
        return _limit_search(response, max_results)

    if not write_scope_enabled(settings, "chapters"):
        return

    @mcp.tool(name="create_chapter", description="Create a chapter in a specified volume.")
    async def create_chapter(
        project_id: str, volume_id: str, title: str, content: str = ""
    ) -> dict[str, Any]:
        ensure_writable(settings, "chapters")
        if len(content) > _MAX_CHAPTER_CONTENT:
            raise ValueError(f"content must be at most {_MAX_CHAPTER_CONTENT} characters.")
        project_id = non_empty(project_id, name="project_id")
        volume_id = non_empty(volume_id, name="volume_id")
        await client.get_project(project_id)
        volume = await client.get_volume(volume_id)
        if field(volume, "project_id") != project_id:
            raise ValueError("volume_id does not belong to project_id.")
        return as_data(
            await client.create_chapter(
                project_id,
                volume_id=volume_id,
                title=non_empty(title, name="title"),
                content=content,
            )
        )

    @mcp.tool(
        name="update_chapter",
        description=(
            "Update explicitly supplied chapter title or content with optional concurrency check."
        ),
    )
    async def update_chapter(
        chapter_id: str,
        title: str | None = None,
        content: str | None = None,
        expected_updated_at: str | None = None,
    ) -> dict[str, Any]:
        ensure_writable(settings, "chapters")
        if title is None and content is None:
            raise ValueError("Provide title and/or content to update a chapter.")
        if content is not None and len(content) > _MAX_CHAPTER_CONTENT:
            raise ValueError(f"content must be at most {_MAX_CHAPTER_CONTENT} characters.")
        chapter_id = non_empty(chapter_id, name="chapter_id")
        # The HTTP adapter reads and compares the current timestamp when this
        # guard is supplied, including correct ISO-8601 timezone parsing.
        return as_data(
            await client.update_chapter(
                chapter_id,
                title=non_empty(title, name="title") if title is not None else None,
                content=content,
                expected_updated_at=expected_updated_at,
            )
        )

    @mcp.tool(
        name="move_chapter",
        description="Move a chapter to a volume in the same OpenFic project.",
    )
    async def move_chapter(chapter_id: str, volume_id: str) -> dict[str, Any]:
        ensure_writable(settings, "chapters")
        chapter_id = non_empty(chapter_id, name="chapter_id")
        volume_id = non_empty(volume_id, name="volume_id")
        chapter = await client.get_chapter(chapter_id)
        volume = await client.get_volume(volume_id)
        if field(chapter, "project_id") != field(volume, "project_id"):
            raise ValueError("target volume must belong to the chapter's project.")
        return as_data(
            await client.move_chapter(chapter_id, volume_id)
        )

    @mcp.tool(
        name="delete_chapter",
        description="Irreversibly delete one chapter. Requires confirm=true.",
    )
    async def delete_chapter(chapter_id: str, confirm: bool = False) -> dict[str, bool]:
        ensure_writable(settings, "chapters")
        require_delete_confirmation(confirm)
        chapter_id = non_empty(chapter_id, name="chapter_id")
        await client.delete_chapter(chapter_id)
        return {"deleted": True}
