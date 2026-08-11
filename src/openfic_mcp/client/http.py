"""A bounded asynchronous adapter for OpenFic's public HTTP API."""

from __future__ import annotations

import asyncio
from collections.abc import Mapping
from datetime import datetime
from time import perf_counter
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel
from pydantic import ValidationError as PydanticValidationError

from ..compatibility import CompatibilityResult, evaluate_compatibility
from ..config import Settings
from ..errors import (
    ConflictError,
    IncompatibleOpenFicError,
    NotFoundError,
    OpenFicApiError,
    OpenFicTimeoutError,
    OpenFicUnavailableError,
    ReadOnlyModeError,
    ValidationError,
)
from ..logging import get_logger
from . import endpoints
from .models import (
    Chapter,
    ChapterSearchResponse,
    ChapterSummaryListResponse,
    Character,
    CharacterListResponse,
    CharacterSearchResponse,
    CreateChapterRequest,
    CreateVolumeRequest,
    HealthResponse,
    LongTermSummaryListResponse,
    Note,
    NoteCategory,
    NoteSearchResponse,
    NoteTreeResponse,
    Project,
    ProjectListResponse,
    UpdateChapterRequest,
    UpdateVolumeRequest,
    Volume,
    VolumeTreeResponse,
    Worldbook,
    WorldbookEntry,
    WorldbookEntryListResponse,
    WorldbookEntrySearchResponse,
)

_ModelT = TypeVar("_ModelT", bound=BaseModel)
_GET_RETRY_ATTEMPTS = 3
_RETRYABLE_STATUS_CODES = frozenset({502, 503, 504})


class OpenFicClient:
    """The sole component allowed to issue requests to an OpenFic server."""

    def __init__(self, settings: Settings, *, client: httpx.AsyncClient | None = None) -> None:
        self.settings = settings
        self._client = client or httpx.AsyncClient(
            base_url=settings.api_base_url,
            headers={
                "Accept": "application/json",
                "User-Agent": "openfic-mcp/0.1.0",
            },
            follow_redirects=False,
        )
        self._owns_client = client is None
        self._logger = get_logger("http")

    async def __aenter__(self) -> OpenFicClient:
        return self

    async def __aexit__(self, *_: object) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        """Close the owned HTTP connection pool at MCP process shutdown."""
        if self._owns_client and not self._client.is_closed:
            await self._client.aclose()

    async def health(self) -> HealthResponse:
        return await self._get_model(endpoints.HEALTH, HealthResponse)

    async def compatibility(self) -> CompatibilityResult:
        """Probe health and classify version safety without calling private APIs."""
        return evaluate_compatibility((await self.health()).version)

    async def list_projects(self, *, page: int = 1, page_size: int = 20) -> ProjectListResponse:
        return await self._get_model(
            endpoints.PROJECTS, ProjectListResponse, params={"page": page, "page_size": page_size}
        )

    async def get_project(self, project_id: str) -> Project:
        return await self._get_model(endpoints.project(project_id), Project)

    async def create_project(self, *, title: str, description: str | None = None) -> Project:
        await self._ensure_writable()
        form_data: dict[str, str] = {"title": title}
        if description is not None:
            form_data["description"] = description
        return await self._request_model("POST", endpoints.PROJECTS, Project, data=form_data)

    async def update_project(
        self, project_id: str, *, title: str | None = None, description: str | None = None
    ) -> Project:
        await self._ensure_writable()
        form_data = {
            key: value
            for key, value in {"title": title, "description": description}.items()
            if value is not None
        }
        if not form_data:
            raise ValueError("At least one project field must be supplied for update.")
        return await self._request_model(
            "PATCH", endpoints.project(project_id), Project, data=form_data
        )

    async def list_volumes(self, project_id: str) -> list[Volume]:
        payload = await self._request("GET", endpoints.project_volumes(project_id))
        return self._validate_list(payload, Volume)

    async def get_volume(self, volume_id: str) -> Volume:
        return await self._get_model(endpoints.volume(volume_id), Volume)

    async def create_volume(
        self, project_id: str, *, title: str, description: str | None = None
    ) -> Volume:
        await self._ensure_writable()
        request = CreateVolumeRequest(title=title, description=description)
        return await self._request_model(
            "POST",
            endpoints.project_volumes(project_id),
            Volume,
            json=request.model_dump(exclude_none=True),
        )

    async def update_volume(
        self, volume_id: str, *, title: str | None = None, description: str | None = None
    ) -> Volume:
        await self._ensure_writable()
        request = UpdateVolumeRequest(title=title, description=description)
        payload = request.model_dump(exclude_none=True)
        if not payload:
            raise ValueError("At least one volume field must be supplied for update.")
        return await self._request_model("PATCH", endpoints.volume(volume_id), Volume, json=payload)

    async def list_chapters(self, project_id: str) -> VolumeTreeResponse:
        return await self._get_model(endpoints.project_chapters(project_id), VolumeTreeResponse)

    async def get_chapter(self, chapter_id: str) -> Chapter:
        return await self._get_model(endpoints.chapter(chapter_id), Chapter)

    async def search_chapters(self, project_id: str, query: str) -> ChapterSearchResponse:
        return await self._get_model(
            endpoints.search_chapters(project_id), ChapterSearchResponse, params={"q": query}
        )

    async def list_chapter_summaries(
        self,
        project_id: str,
        *,
        page: int = 1,
        page_size: int = 50,
        volume_id: str | None = None,
        query: str | None = None,
    ) -> ChapterSummaryListResponse:
        params: dict[str, str | int] = {"page": page, "page_size": page_size}
        if volume_id is not None:
            params["volume_id"] = volume_id
        if query is not None:
            params["q"] = query
        return await self._get_model(
            endpoints.chapter_summaries(project_id), ChapterSummaryListResponse, params=params
        )

    async def list_long_term_summaries(
        self,
        project_id: str,
        *,
        page: int = 1,
        page_size: int = 100,
        query: str | None = None,
    ) -> LongTermSummaryListResponse:
        params: dict[str, str | int] = {"page": page, "page_size": page_size}
        if query is not None:
            params["q"] = query
        return await self._get_model(
            endpoints.long_term_summaries(project_id), LongTermSummaryListResponse, params=params
        )

    async def create_chapter(
        self, project_id: str, *, volume_id: str, title: str, content: str = ""
    ) -> Chapter:
        await self._ensure_writable()
        request = CreateChapterRequest(volume_id=volume_id, title=title, content=content)
        return await self._request_model(
            "POST",
            endpoints.project_chapters(project_id),
            Chapter,
            json=request.model_dump(exclude_none=True),
        )

    async def delete_chapter(self, chapter_id: str) -> None:
        await self._ensure_writable()
        await self._request("DELETE", endpoints.chapter(chapter_id))

    async def update_chapter(
        self,
        chapter_id: str,
        *,
        title: str | None = None,
        content: str | None = None,
        expected_updated_at: str | None = None,
    ) -> Chapter:
        await self._ensure_writable()
        request = UpdateChapterRequest(title=title, content=content)
        payload = request.model_dump(exclude_none=True)
        if not payload:
            raise ValueError("At least one chapter field must be supplied for update.")
        if expected_updated_at is not None:
            current = await self.get_chapter(chapter_id)
            if not self._timestamps_equal(current.updated_at, expected_updated_at):
                raise ConflictError(
                    "Chapter has changed since expected_updated_at; read it again before "
                    "overwriting.",
                    status_code=409,
                )
        return await self._request_model(
            "PATCH", endpoints.chapter(chapter_id), Chapter, json=payload
        )

    async def move_chapter(self, chapter_id: str, volume_id: str) -> Chapter:
        await self._ensure_writable()
        chapter, target_volume = await asyncio.gather(
            self.get_chapter(chapter_id), self.get_volume(volume_id)
        )
        if chapter.project_id != target_volume.project_id:
            raise ValidationError(
                "Target volume must belong to the same project as the chapter.", status_code=422
            )
        return await self._request_model(
            "POST",
            endpoints.move_chapter_to_volume(chapter_id),
            Chapter,
            json={"volume_id": volume_id},
        )

    async def list_characters(self, project_id: str) -> CharacterListResponse:
        return await self._get_model(
            endpoints.project_characters(project_id), CharacterListResponse
        )

    async def get_character(self, character_id: str) -> Character:
        return await self._get_model(endpoints.character(character_id), Character)

    async def search_characters(self, project_id: str, query: str) -> CharacterSearchResponse:
        return await self._get_model(
            endpoints.search_characters(project_id), CharacterSearchResponse, params={"q": query}
        )

    async def create_character(
        self, project_id: str, *, name: str, description: str = ""
    ) -> Character:
        await self._ensure_writable()
        return await self._request_model(
            "POST", endpoints.project_characters(project_id), Character,
            data={"name": name, "description": description},
        )

    async def update_character(
        self,
        character_id: str,
        *,
        name: str | None = None,
        description: str | None = None,
        is_favorited: bool | None = None,
    ) -> Character:
        await self._ensure_writable()
        data = {
            key: value
            for key, value in {
                "name": name,
                "description": description,
                "is_favorited": is_favorited,
            }.items()
            if value is not None
        }
        if not data:
            raise ValueError("At least one character field must be supplied for update.")
        return await self._request_model(
            "PATCH", endpoints.character(character_id), Character, data=data
        )

    async def delete_character(self, character_id: str) -> None:
        await self._ensure_writable()
        await self._request("DELETE", endpoints.character(character_id))

    async def list_notes(self, project_id: str) -> NoteTreeResponse:
        return await self._get_model(endpoints.project_notes(project_id), NoteTreeResponse)

    async def get_note(self, note_id: str) -> Note:
        return await self._get_model(endpoints.note(note_id), Note)

    async def search_notes(self, project_id: str, query: str) -> NoteSearchResponse:
        return await self._get_model(
            endpoints.search_notes(project_id), NoteSearchResponse, params={"q": query}
        )

    async def create_note(
        self, project_id: str, *, category_id: str | None, title: str, content: str = ""
    ) -> Note:
        await self._ensure_writable()
        return await self._request_model(
            "POST", endpoints.project_notes(project_id), Note,
            json={"category_id": category_id, "title": title, "content": content},
        )

    async def update_note(
        self, note_id: str, *, title: str | None = None, content: str | None = None
    ) -> Note:
        await self._ensure_writable()
        payload = {
            key: value
            for key, value in {"title": title, "content": content}.items()
            if value is not None
        }
        if not payload:
            raise ValueError("At least one note field must be supplied for update.")
        return await self._request_model("PATCH", endpoints.note(note_id), Note, json=payload)

    async def create_note_category(
        self, project_id: str, *, title: str, parent_id: str | None = None
    ) -> NoteCategory:
        await self._ensure_writable()
        return await self._request_model(
            "POST", endpoints.project_note_categories(project_id), NoteCategory,
            json={"title": title, "parent_id": parent_id},
        )

    async def update_note_category(self, category_id: str, *, title: str) -> NoteCategory:
        await self._ensure_writable()
        return await self._request_model(
            "PATCH", endpoints.note_category(category_id), NoteCategory, json={"title": title}
        )

    async def delete_note(self, note_id: str) -> None:
        await self._ensure_writable()
        await self._request("DELETE", endpoints.note(note_id))

    async def delete_note_category(self, category_id: str) -> None:
        await self._ensure_writable()
        await self._request("DELETE", endpoints.note_category(category_id))

    async def get_worldbook(self, world_info_id: str) -> Worldbook:
        return await self._get_model(endpoints.worldbook(world_info_id), Worldbook)

    async def list_worldbook_entries(self, world_info_id: str) -> WorldbookEntryListResponse:
        return await self._get_model(
            endpoints.worldbook_entries(world_info_id), WorldbookEntryListResponse
        )

    async def get_worldbook_entry(self, entry_id: str) -> WorldbookEntry:
        return await self._get_model(endpoints.worldbook_entry(entry_id), WorldbookEntry)

    async def search_worldbook_entries(
        self, world_info_id: str, query: str
    ) -> WorldbookEntrySearchResponse:
        return await self._get_model(
            endpoints.search_worldbook_entries(world_info_id),
            WorldbookEntrySearchResponse,
            params={"q": query},
        )

    async def create_worldbook_entry(
        self,
        world_info_id: str,
        *,
        name: str,
        content: str = "",
        token_count: int = 0,
        is_enabled: bool = True,
    ) -> WorldbookEntry:
        await self._ensure_writable()
        return await self._request_model(
            "POST", endpoints.worldbook_entries(world_info_id), WorldbookEntry,
            json={
                "name": name, "content": content, "token_count": token_count,
                "is_enabled": is_enabled,
            },
        )

    async def update_worldbook_entry(
        self,
        entry_id: str,
        *,
        name: str | None = None,
        content: str | None = None,
        token_count: int | None = None,
        is_enabled: bool | None = None,
    ) -> WorldbookEntry:
        await self._ensure_writable()
        payload = {
            key: value
            for key, value in {
                "name": name, "content": content, "token_count": token_count,
                "is_enabled": is_enabled,
            }.items()
            if value is not None
        }
        if not payload:
            raise ValueError("At least one worldbook entry field must be supplied for update.")
        return await self._request_model(
            "PATCH", endpoints.worldbook_entry(entry_id), WorldbookEntry, json=payload
        )

    async def delete_worldbook_entry(self, entry_id: str) -> None:
        await self._ensure_writable()
        await self._request("DELETE", endpoints.worldbook_entry(entry_id))

    async def _ensure_writable(self) -> None:
        if self.settings.read_only:
            raise ReadOnlyModeError(
                "OpenFic MCP is running in read-only mode; set "
                "OPENFIC_MCP_READ_ONLY=false and restart."
            )
        compatibility = await self.compatibility()
        if not compatibility.write_allowed:
            raise IncompatibleOpenFicError(
                "OpenFic version is not verified for write operations; "
                "writes are disabled for safety."
            )

    async def _get_model(
        self, path: str, model: type[_ModelT], *, params: Mapping[str, Any] | None = None
    ) -> _ModelT:
        return self._validate_model(await self._request("GET", path, params=params), model)

    async def _request_model(
        self,
        method: str,
        path: str,
        model: type[_ModelT],
        **kwargs: Any,
    ) -> _ModelT:
        return self._validate_model(await self._request(method, path, **kwargs), model)

    async def _request(self, method: str, path: str, **kwargs: Any) -> Any:
        attempts = _GET_RETRY_ATTEMPTS if method == "GET" else 1
        for attempt in range(attempts):
            started_at = perf_counter()
            try:
                response = await self._client.request(
                    method, path, timeout=self._timeout_for(method), **kwargs
                )
            except httpx.TimeoutException as exc:
                if method == "GET" and attempt + 1 < attempts:
                    await asyncio.sleep(0.1 * (2**attempt))
                    continue
                raise OpenFicTimeoutError("OpenFic API request timed out.") from exc
            except httpx.TransportError as exc:
                if method == "GET" and attempt + 1 < attempts:
                    await asyncio.sleep(0.1 * (2**attempt))
                    continue
                raise OpenFicUnavailableError(
                    "OpenFic API is unavailable at the configured base URL."
                ) from exc

            self._logger.info(
                "openfic_http method=%s path=%s status=%s request_id=%s elapsed_ms=%d",
                method,
                path,
                response.status_code,
                response.headers.get("x-request-id", "-"),
                (perf_counter() - started_at) * 1000,
            )
            self._check_response_size(response)
            if (
                response.status_code in _RETRYABLE_STATUS_CODES
                and method == "GET"
                and attempt + 1 < attempts
            ):
                await asyncio.sleep(0.1 * (2**attempt))
                continue
            if response.is_error:
                raise self._api_error(response)
            if response.status_code == 204:
                return None
            try:
                return response.json()
            except ValueError as exc:
                raise IncompatibleOpenFicError(
                    "OpenFic returned invalid JSON for a successful API response."
                ) from exc
        raise AssertionError("Unreachable request retry state")

    def _timeout_for(self, method: str) -> httpx.Timeout:
        operation_timeout = (
            self.settings.read_timeout if method == "GET" else self.settings.write_timeout
        )
        return httpx.Timeout(
            connect=self.settings.connect_timeout,
            read=operation_timeout,
            write=operation_timeout,
            pool=self.settings.connect_timeout,
        )

    def _check_response_size(self, response: httpx.Response) -> None:
        content_length = response.headers.get("content-length")
        if content_length is not None:
            try:
                if int(content_length) > self.settings.max_response_bytes:
                    raise IncompatibleOpenFicError(
                        "OpenFic response exceeds the configured size limit."
                    )
            except ValueError:
                pass
        if len(response.content) > self.settings.max_response_bytes:
            raise IncompatibleOpenFicError("OpenFic response exceeds the configured size limit.")

    def _api_error(self, response: httpx.Response) -> OpenFicApiError:
        detail: Any = None
        try:
            payload = response.json()
            detail = payload.get("detail") if isinstance(payload, dict) else payload
        except ValueError:
            detail = response.text[:500] if response.text else None
        message = f"OpenFic API returned HTTP {response.status_code}."
        if isinstance(detail, str) and detail:
            message = f"{message} {detail}"
        common = {
            "status_code": response.status_code,
            "request_id": response.headers.get("x-request-id"),
            "detail": detail,
        }
        if response.status_code == 404:
            return NotFoundError(message, **common)
        if response.status_code in {400, 422}:
            return ValidationError(message, **common)
        if response.status_code == 409:
            return ConflictError(message, **common)
        return OpenFicApiError(message, **common)

    @staticmethod
    def _validate_model(payload: Any, model: type[_ModelT]) -> _ModelT:
        try:
            return model.model_validate(payload)
        except PydanticValidationError as exc:
            raise IncompatibleOpenFicError(
                f"OpenFic response did not match the expected {model.__name__} schema."
            ) from exc

    @staticmethod
    def _validate_list(payload: Any, model: type[_ModelT]) -> list[_ModelT]:
        if not isinstance(payload, list):
            raise IncompatibleOpenFicError("OpenFic response did not contain the expected list.")
        try:
            return [model.model_validate(item) for item in payload]
        except PydanticValidationError as exc:
            raise IncompatibleOpenFicError(
                f"OpenFic list response did not match the expected {model.__name__} schema."
            ) from exc

    @staticmethod
    def _timestamps_equal(current: datetime, expected: str) -> bool:
        try:
            candidate = datetime.fromisoformat(expected.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("expected_updated_at must be an ISO 8601 timestamp.") from None
        return current == candidate
