"""Project MCP tools backed by the typed OpenFic client."""

from __future__ import annotations

from typing import Any

from ._common import as_data, bounded, ensure_writable, non_empty, write_scope_enabled


def register_project_tools(mcp: Any, client: Any, settings: Any) -> None:
    """Register project read tools and guarded writes."""

    @mcp.tool(name="list_projects", description="List OpenFic projects with pagination.")
    async def list_projects(page: int = 1, page_size: int = 20) -> dict[str, Any]:
        bounded(page, name="page", minimum=1, maximum=1_000_000)
        bounded(page_size, name="page_size", minimum=1, maximum=100)
        return as_data(await client.list_projects(page=page, page_size=page_size))

    @mcp.tool(name="get_project", description="Get details of a single OpenFic project.")
    async def get_project(project_id: str) -> dict[str, Any]:
        return as_data(await client.get_project(non_empty(project_id, name="project_id")))

    @mcp.tool(
        name="get_project_summary",
        description="Get a compact project summary, including description and writing statistics.",
    )
    async def get_project_summary(project_id: str) -> dict[str, Any]:
        project = as_data(await client.get_project(non_empty(project_id, name="project_id")))
        return {
            key: project.get(key)
            for key in ("id", "title", "description", "word_count", "chapter_count", "updated_at")
        }

    if not write_scope_enabled(settings, "projects"):
        return

    @mcp.tool(name="create_project", description="Create a new OpenFic project.")
    async def create_project(title: str, description: str | None = None) -> dict[str, Any]:
        ensure_writable(settings, "projects")
        title = non_empty(title, name="title")
        if description is not None and len(description) > 20_000:
            raise ValueError("description must be at most 20000 characters.")
        return as_data(await client.create_project(title=title, description=description))

    @mcp.tool(
        name="update_project",
        description="Update explicitly supplied project title or description.",
    )
    async def update_project(
        project_id: str, title: str | None = None, description: str | None = None
    ) -> dict[str, Any]:
        ensure_writable(settings, "projects")
        if title is None and description is None:
            raise ValueError("Provide title and/or description to update a project.")
        if title is not None:
            title = non_empty(title, name="title")
        if description is not None and len(description) > 20_000:
            raise ValueError("description must be at most 20000 characters.")
        return as_data(
            await client.update_project(
                non_empty(project_id, name="project_id"), title=title, description=description
            )
        )
