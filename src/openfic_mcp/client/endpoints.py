"""The only module that owns OpenFic API paths and path encoding."""

from __future__ import annotations

from urllib.parse import quote

HEALTH = "/health"
PROJECTS = "/projects"
VOLUMES = "/volumes"
CHAPTERS = "/chapters"
CHARACTERS = "/characters"
NOTES = "/notes"
WORLD_INFO = "/world-info"
WORLD_INFO_ENTRIES = "/world-info-entries"
OPENAPI = "/openapi.json"


def _id(value: str) -> str:
    return quote(value, safe="")


def project(project_id: str) -> str:
    return f"{PROJECTS}/{_id(project_id)}"


def project_volumes(project_id: str) -> str:
    return f"{project(project_id)}/volumes"


def volume(volume_id: str) -> str:
    return f"{VOLUMES}/{_id(volume_id)}"


def project_chapters(project_id: str) -> str:
    return f"{project(project_id)}/chapters"


def search_chapters(project_id: str) -> str:
    return f"{project_chapters(project_id)}/search"


def chapter_summaries(project_id: str) -> str:
    return f"{project(project_id)}/chapter-context/summaries/chapters"


def long_term_summaries(project_id: str) -> str:
    return f"{project(project_id)}/chapter-context/summaries/long-term"


def chapter(chapter_id: str) -> str:
    return f"{CHAPTERS}/{_id(chapter_id)}"


def move_chapter_to_volume(chapter_id: str) -> str:
    return f"{chapter(chapter_id)}/move-to-volume"


def project_characters(project_id: str) -> str:
    return f"{project(project_id)}/characters"


def search_characters(project_id: str) -> str:
    return f"{project_characters(project_id)}/search"


def character(character_id: str) -> str:
    return f"{CHARACTERS}/{_id(character_id)}"


def project_notes(project_id: str) -> str:
    return f"{project(project_id)}/notes"


def search_notes(project_id: str) -> str:
    return f"{project_notes(project_id)}/search"


def note(note_id: str) -> str:
    return f"{NOTES}/{_id(note_id)}"


def project_note_categories(project_id: str) -> str:
    return f"{project(project_id)}/note-categories"


def note_category(category_id: str) -> str:
    return f"/note-categories/{_id(category_id)}"


def worldbook(world_info_id: str) -> str:
    return f"{WORLD_INFO}/{_id(world_info_id)}"


def worldbook_entries(world_info_id: str) -> str:
    return f"{worldbook(world_info_id)}/entries"


def search_worldbook_entries(world_info_id: str) -> str:
    return f"{worldbook_entries(world_info_id)}/search"


def worldbook_entry(entry_id: str) -> str:
    return f"{WORLD_INFO_ENTRIES}/{_id(entry_id)}"
