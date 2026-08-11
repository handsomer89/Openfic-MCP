"""Standalone MCP adapter for the OpenFic local HTTP API."""

from .server import create_server

__all__ = ["create_server"]
