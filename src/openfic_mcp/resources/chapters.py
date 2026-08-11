"""Read-only OpenFic MCP resources.

Resources are intentionally JSON strings because MCP hosts can consume them
without assuming the Python models used by the HTTP adapter.
"""

from __future__ import annotations

import json
from typing import Any

from openfic_mcp.tools._common import as_data, non_empty


def _json(value: Any) -> str:
    return json.dumps(as_data(value), ensure_ascii=False, indent=2, sort_keys=True)


def register_resources(mcp: Any, client: Any) -> None:
    """Register project, outline, and full-chapter read resources."""

    @mcp.resource(
        "openfic://projects/{project_id}",
        name="OpenFic project",
        description="Metadata for an OpenFic project.",
        mime_type="application/json",
    )
    async def project_resource(project_id: str) -> str:
        return _json(await client.get_project(non_empty(project_id, name="project_id")))

    @mcp.resource(
        "openfic://projects/{project_id}/outline",
        name="OpenFic project outline",
        description="Volumes and chapter summaries for an OpenFic project, without chapter bodies.",
        mime_type="application/json",
    )
    async def project_outline_resource(project_id: str) -> str:
        return _json(await client.list_chapters(non_empty(project_id, name="project_id")))

    @mcp.resource(
        "openfic://chapters/{chapter_id}",
        name="OpenFic chapter",
        description="Full chapter metadata and content.",
        mime_type="application/json",
    )
    async def chapter_resource(chapter_id: str) -> str:
        return _json(await client.get_chapter(non_empty(chapter_id, name="chapter_id")))

