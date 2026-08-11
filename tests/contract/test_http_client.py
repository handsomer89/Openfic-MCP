from __future__ import annotations

import json

import httpx
import pytest
import respx

from openfic_mcp.client.http import OpenFicClient
from openfic_mcp.config import Settings
from openfic_mcp.errors import (
    ConflictError,
    IncompatibleOpenFicError,
    NotFoundError,
    ReadOnlyModeError,
    ValidationError,
)


@pytest.fixture
def settings() -> Settings:
    return Settings(_env_file=None)


def _project_payload() -> dict[str, object]:
    return {
        "id": "project-1",
        "title": "中文小说",
        "description": "简介",
        "word_count": 0,
        "chapter_count": 0,
        "cover_url": None,
        "created_at": "2026-08-09T00:00:00Z",
        "updated_at": "2026-08-09T00:00:00Z",
    }


def _chapter_payload() -> dict[str, object]:
    return {
        "id": "chapter-1",
        "project_id": "project-1",
        "volume_id": "volume-1",
        "title": "第一章",
        "content": "正文",
        "word_count": 2,
        "order": 1,
        "created_at": "2026-08-09T00:00:00Z",
        "updated_at": "2026-08-09T00:00:00Z",
    }


@pytest.mark.asyncio
async def test_health_accepts_additive_fields(settings: Settings) -> None:
    async with httpx.AsyncClient(base_url=settings.api_base_url) as transport:
        client = OpenFicClient(settings, client=transport)
        with respx.mock(base_url=settings.api_base_url) as mock:
            route = mock.get("/health").respond(
                200, json={"status": "ok", "version": "0.9.2", "future_field": "ignored"}
            )

            health = await client.health()

    assert route.called
    assert health.status == "ok"
    assert health.version == "0.9.2"


@pytest.mark.asyncio
async def test_list_projects_sends_pagination_and_validates_response(settings: Settings) -> None:
    payload = {
        "items": [_project_payload()],
        "total": 1,
        "page": 2,
        "page_size": 10,
    }
    async with httpx.AsyncClient(base_url=settings.api_base_url) as transport:
        client = OpenFicClient(settings, client=transport)
        with respx.mock(base_url=settings.api_base_url) as mock:
            route = mock.get("/projects", params={"page": 2, "page_size": 10}).respond(
                200, json=payload
            )

            projects = await client.list_projects(page=2, page_size=10)

    assert route.called
    assert projects.items[0].title == "中文小说"
    assert projects.total == 1


@pytest.mark.asyncio
async def test_summary_lists_use_public_context_endpoints(settings: Settings) -> None:
    chapter_payload = {
        "items": [
            {
                "chapter_id": "chapter-1", "chapter_order": 1, "chapter_title": "Chapter 1",
                "status": "completed", "summary": "Summary", "characters": [], "locations": [],
            }
        ],
        "total": 1, "page": 1, "page_size": 50,
    }
    long_term_payload = {
        "items": [
            {
                "start_order": 1, "end_order": 10, "status": "completed", "summary": "Arc summary",
            }
        ],
        "total": 1, "page": 1, "page_size": 100,
    }
    async with httpx.AsyncClient(base_url=settings.api_base_url) as transport:
        client = OpenFicClient(settings, client=transport)
        with respx.mock(base_url=settings.api_base_url) as mock:
            chapters = mock.get(
                "/projects/project-1/chapter-context/summaries/chapters",
                params={"page": 1, "page_size": 50},
            ).respond(200, json=chapter_payload)
            long_term = mock.get(
                "/projects/project-1/chapter-context/summaries/long-term",
                params={"page": 1, "page_size": 100},
            ).respond(200, json=long_term_payload)

            chapter_summaries = await client.list_chapter_summaries("project-1")
            long_term_summaries = await client.list_long_term_summaries("project-1")

    assert chapters.called
    assert long_term.called
    assert chapter_summaries.items[0].summary == "Summary"
    assert long_term_summaries.items[0].start_order == 1


@pytest.mark.asyncio
async def test_not_found_is_mapped_to_domain_error(settings: Settings) -> None:
    async with httpx.AsyncClient(base_url=settings.api_base_url) as transport:
        client = OpenFicClient(settings, client=transport)
        with respx.mock(base_url=settings.api_base_url) as mock:
            mock.get("/projects/missing").respond(404, json={"detail": "project not found"})

            with pytest.raises(NotFoundError, match="project not found") as error:
                await client.get_project("missing")

    assert error.value.status_code == 404


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("status", "error_type"), [(422, ValidationError), (409, ConflictError)]
)
async def test_http_validation_and_conflict_are_mapped(
    settings: Settings, status: int, error_type: type[Exception]
) -> None:
    async with httpx.AsyncClient(base_url=settings.api_base_url) as transport:
        client = OpenFicClient(settings, client=transport)
        with respx.mock(base_url=settings.api_base_url) as mock:
            mock.get("/projects/project-1").respond(status, json={"detail": "request rejected"})

            with pytest.raises(error_type):
                await client.get_project("project-1")


@pytest.mark.asyncio
async def test_create_project_uses_form_data_when_writes_enabled() -> None:
    settings = Settings(OPENFIC_MCP_READ_ONLY=False, _env_file=None)
    async with httpx.AsyncClient(base_url=settings.api_base_url) as transport:
        client = OpenFicClient(settings, client=transport)
        with respx.mock(base_url=settings.api_base_url) as mock:
            mock.get("/health").respond(200, json={"status": "ok", "version": "0.9.2"})
            route = mock.post("/projects").respond(201, json=_project_payload())

            project = await client.create_project(title="标题", description="简介")

    assert route.called
    assert route.calls.last.request.headers["content-type"].startswith(
        "application/x-www-form-urlencoded"
    )
    assert b"title=" in route.calls.last.request.content
    assert project.id == "project-1"


@pytest.mark.asyncio
async def test_create_chapter_uses_json_and_encodes_project_id() -> None:
    settings = Settings(OPENFIC_MCP_READ_ONLY=False, _env_file=None)
    async with httpx.AsyncClient(base_url=settings.api_base_url) as transport:
        client = OpenFicClient(settings, client=transport)
        with respx.mock(base_url=settings.api_base_url) as mock:
            mock.get("/health").respond(200, json={"status": "ok", "version": "0.9.2"})
            route = mock.post("/projects/project%2Funsafe/chapters").respond(
                201, json=_chapter_payload()
            )

            chapter = await client.create_chapter(
                "project/unsafe", volume_id="volume-1", title="第一章", content="正文"
            )

    assert route.called
    assert json.loads(route.calls.last.request.content) == {
        "volume_id": "volume-1",
        "title": "第一章",
        "content": "正文",
    }
    assert chapter.title == "第一章"


@pytest.mark.asyncio
async def test_delete_chapter_accepts_no_content_response() -> None:
    settings = Settings(OPENFIC_MCP_READ_ONLY=False, _env_file=None)
    async with httpx.AsyncClient(base_url=settings.api_base_url) as transport:
        client = OpenFicClient(settings, client=transport)
        with respx.mock(base_url=settings.api_base_url) as mock:
            mock.get("/health").respond(200, json={"status": "ok", "version": "0.9.2"})
            route = mock.delete("/chapters/chapter-1").respond(204)

            await client.delete_chapter("chapter-1")

    assert route.called


@pytest.mark.asyncio
async def test_get_retries_temporary_gateway_failure(settings: Settings) -> None:
    async with httpx.AsyncClient(base_url=settings.api_base_url) as transport:
        client = OpenFicClient(settings, client=transport)
        with respx.mock(base_url=settings.api_base_url) as mock:
            route = mock.get("/health").mock(
                side_effect=[
                    httpx.Response(503, json={"detail": "temporarily unavailable"}),
                    httpx.Response(200, json={"status": "ok", "version": "0.9.2"}),
                ]
            )

            health = await client.health()

    assert route.call_count == 2
    assert health.status == "ok"


@pytest.mark.asyncio
async def test_read_only_blocks_mutation_without_http_request(settings: Settings) -> None:
    async with httpx.AsyncClient(base_url=settings.api_base_url) as transport:
        client = OpenFicClient(settings, client=transport)
        with respx.mock(base_url=settings.api_base_url) as mock, pytest.raises(ReadOnlyModeError):
            await client.create_volume("project-1", title="第一卷")

    assert not mock.calls


@pytest.mark.asyncio
async def test_unverified_version_blocks_mutation_before_post() -> None:
    settings = Settings(OPENFIC_MCP_READ_ONLY=False, _env_file=None)
    async with httpx.AsyncClient(base_url=settings.api_base_url) as transport:
        client = OpenFicClient(settings, client=transport)
        with respx.mock(base_url=settings.api_base_url) as mock:
            health = mock.get("/health").respond(200, json={"status": "ok", "version": "0.0.0"})
            with pytest.raises(IncompatibleOpenFicError, match="not verified for write"):
                await client.create_project(title="title")

    assert health.called
    assert all(call.request.method == "GET" for call in mock.calls)
