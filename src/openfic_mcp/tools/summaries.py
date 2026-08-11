"""Read-only MCP tools for OpenFic's generated writing summaries."""

from __future__ import annotations

from typing import Any

from ._common import as_data, bounded, non_empty


def _pagination(page: int, page_size: int) -> tuple[int, int]:
    return (
        bounded(page, name="page", minimum=1, maximum=10_000),
        bounded(page_size, name="page_size", minimum=1, maximum=100),
    )


def _query(value: str | None) -> str | None:
    return non_empty(value, name="query", maximum=500) if value is not None else None


def register_summary_tools(mcp: Any, client: Any, settings: Any) -> None:
    """Register generated chapter and long-term summary read tools."""
    del settings  # Summary endpoints are read-only and always available.

    @mcp.tool(
        name="list_chapter_summaries",
        description=(
            "List generated chapter summaries. Use page_size=50 to read recent "
            "chapter-summary context before writing."
        ),
    )
    async def list_chapter_summaries(
        project_id: str,
        page: int = 1,
        page_size: int = 50,
        volume_id: str | None = None,
        query: str | None = None,
    ) -> dict[str, Any]:
        page, page_size = _pagination(page, page_size)
        return as_data(
            await client.list_chapter_summaries(
                non_empty(project_id, name="project_id"),
                page=page,
                page_size=page_size,
                volume_id=non_empty(volume_id, name="volume_id") if volume_id else None,
                query=_query(query),
            )
        )

    @mcp.tool(
        name="list_long_term_summaries",
        description=(
            "List generated long-term (interval) summaries. Use page_size=100 to read "
            "all available interval context before writing."
        ),
    )
    async def list_long_term_summaries(
        project_id: str,
        page: int = 1,
        page_size: int = 100,
        query: str | None = None,
    ) -> dict[str, Any]:
        page, page_size = _pagination(page, page_size)
        return as_data(
            await client.list_long_term_summaries(
                non_empty(project_id, name="project_id"),
                page=page,
                page_size=page_size,
                query=_query(query),
            )
        )
