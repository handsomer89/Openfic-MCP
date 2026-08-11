"""OpenFic MCP tool registration functions."""

from .chapters import register_chapter_tools
from .characters import register_character_tools
from .notes import register_note_tools
from .projects import register_project_tools
from .summaries import register_summary_tools
from .system import register_system_tools
from .volumes import register_volume_tools
from .worldbooks import register_worldbook_tools

__all__ = [
    "register_chapter_tools",
    "register_character_tools",
    "register_note_tools",
    "register_project_tools",
    "register_summary_tools",
    "register_system_tools",
    "register_volume_tools",
    "register_worldbook_tools",
]
