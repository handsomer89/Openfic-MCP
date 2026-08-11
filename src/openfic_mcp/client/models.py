"""Pydantic representations of the OpenFic public HTTP API."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class OpenFicModel(BaseModel):
    """Ignore additive upstream fields while requiring known contract fields."""

    model_config = ConfigDict(extra="ignore")


class HealthResponse(OpenFicModel):
    status: str
    version: str


class Project(OpenFicModel):
    id: str
    title: str
    description: str | None
    word_count: int
    chapter_count: int
    cover_url: str | None
    created_at: datetime
    updated_at: datetime


class ProjectListResponse(OpenFicModel):
    items: list[Project]
    total: int
    page: int
    page_size: int


class Volume(OpenFicModel):
    id: str
    project_id: str
    title: str
    description: str | None
    order: int
    chapter_count: int
    created_at: datetime
    updated_at: datetime


class Chapter(OpenFicModel):
    id: str
    project_id: str
    volume_id: str
    title: str
    content: str
    word_count: int
    order: int
    created_at: datetime
    updated_at: datetime


class ChapterListItem(OpenFicModel):
    id: str
    project_id: str
    volume_id: str
    title: str
    word_count: int
    order: int
    created_at: datetime
    updated_at: datetime


class VolumeTreeItem(Volume):
    chapters: list[ChapterListItem]


class VolumeTreeResponse(OpenFicModel):
    volumes: list[VolumeTreeItem]
    total_chapters: int


class ChapterSearchMatch(OpenFicModel):
    line_number: int
    line_text: str


class ChapterSearchResult(OpenFicModel):
    chapter_id: str
    chapter_title: str
    volume_title: str
    matches: list[ChapterSearchMatch]


class ChapterSearchResponse(OpenFicModel):
    results: list[ChapterSearchResult]
    total_chapters: int
    total_matches: int


class ChapterSummaryListItem(OpenFicModel):
    chapter_id: str
    chapter_order: int
    volume_id: str | None = None
    volume_title: str | None = None
    volume_order: int | None = None
    chapter_title: str
    status: str
    is_stale: bool = False
    summary_id: str | None = None
    start_time: str = ""
    end_time: str = ""
    characters: list[str] = Field(default_factory=list)
    locations: list[str] = Field(default_factory=list)
    summary: str = ""
    error_message: str | None = None
    updated_at: datetime | None = None


class ChapterSummaryListResponse(OpenFicModel):
    items: list[ChapterSummaryListItem] = Field(default_factory=list)
    total: int
    page: int
    page_size: int


class LongTermSummaryListItem(OpenFicModel):
    start_order: int
    end_order: int
    start_volume_title: str | None = None
    start_chapter_title: str = ""
    end_volume_title: str | None = None
    end_chapter_title: str = ""
    status: str
    is_stale: bool = False
    summary_id: str | None = None
    start_time: str = ""
    end_time: str = ""
    summary: str = ""
    error_message: str | None = None
    updated_at: datetime | None = None


class LongTermSummaryListResponse(OpenFicModel):
    items: list[LongTermSummaryListItem] = Field(default_factory=list)
    total: int
    page: int
    page_size: int


class CreateVolumeRequest(OpenFicModel):
    title: str = Field(min_length=1, max_length=200)
    description: str | None = None


class UpdateVolumeRequest(OpenFicModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = None


class CreateChapterRequest(OpenFicModel):
    volume_id: str
    title: str = Field(min_length=1, max_length=200)
    content: str = ""
    word_count: int | None = Field(default=None, ge=0)


class UpdateChapterRequest(OpenFicModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    content: str | None = None
    word_count: int | None = Field(default=None, ge=0)


class CharacterListItem(OpenFicModel):
    id: str
    project_id: str
    name: str
    image_url: str | None
    token_count: int
    is_favorited: bool
    created_at: datetime
    updated_at: datetime


class Character(OpenFicModel):
    id: str
    project_id: str
    name: str
    description: str
    image_url: str | None
    is_favorited: bool
    created_at: datetime
    updated_at: datetime


class CharacterListResponse(OpenFicModel):
    items: list[CharacterListItem]
    total: int


class CharacterSearchResponse(OpenFicModel):
    results: list[dict[str, object]]
    total_characters: int
    total_matches: int


class NoteListItem(OpenFicModel):
    id: str
    project_id: str
    category_id: str | None
    title: str
    is_locked: bool
    is_hidden: bool
    created_at: datetime
    updated_at: datetime


class Note(OpenFicModel):
    id: str
    project_id: str
    category_id: str | None
    title: str
    content: str
    is_locked: bool
    is_hidden: bool
    created_at: datetime
    updated_at: datetime


class NoteTreeResponse(OpenFicModel):
    categories: list[dict[str, object]]
    root_notes: list[NoteListItem]
    total_notes: int


class NoteSearchResponse(OpenFicModel):
    results: list[dict[str, object]]
    total_notes: int
    total_matches: int


class NoteCategory(OpenFicModel):
    id: str
    project_id: str
    parent_id: str | None
    title: str
    created_at: datetime
    updated_at: datetime


class Worldbook(OpenFicModel):
    id: str
    project_id: str | None
    name: str
    description: str
    created_at: datetime
    updated_at: datetime


class WorldbookEntryBrief(OpenFicModel):
    id: str
    world_info_id: str
    uid: int
    name: str
    order: int
    token_count: int
    is_enabled: bool
    created_at: datetime
    updated_at: datetime


class WorldbookEntry(OpenFicModel):
    id: str
    world_info_id: str
    uid: int
    name: str
    order: int
    content: str
    token_count: int
    is_enabled: bool
    created_at: datetime
    updated_at: datetime


class WorldbookEntryListResponse(OpenFicModel):
    items: list[WorldbookEntryBrief]
    total: int


class WorldbookEntrySearchResponse(OpenFicModel):
    results: list[dict[str, object]]
    total_entries: int
    total_matches: int
