from __future__ import annotations

import pytest
from pydantic import ValidationError

from openfic_mcp.config import Settings


def test_default_settings_are_local_and_read_only() -> None:
    settings = Settings(_env_file=None)

    assert settings.base_url == "http://127.0.0.1:8000"
    assert settings.api_base_url == "http://127.0.0.1:8000/api/v1"
    assert settings.transport == "stdio"
    assert settings.read_only is True


@pytest.mark.parametrize(
    ("base_url", "allowed"),
    [
        ("http://127.0.0.1:8000", True),
        ("http://[::1]:8000", True),
        ("http://localhost:8000", True),
        ("http://192.168.1.10:8000", False),
    ],
)
def test_base_url_is_loopback_by_default(base_url: str, allowed: bool) -> None:
    if allowed:
        assert Settings(OPENFIC_BASE_URL=base_url, _env_file=None).base_url == base_url
    else:
        with pytest.raises(ValidationError, match="loopback"):
            Settings(OPENFIC_BASE_URL=base_url, _env_file=None)


def test_non_loopback_requires_explicit_override() -> None:
    settings = Settings(
        OPENFIC_BASE_URL="https://openfic.example.test",
        OPENFIC_ALLOW_NON_LOOPBACK=True,
        _env_file=None,
    )

    assert settings.base_url == "https://openfic.example.test"


def test_project_worldbook_map_requires_explicit_json_mapping() -> None:
    settings = Settings(
        OPENFIC_PROJECT_WORLDBOOKS='{"project-1":"worldbook-1"}', _env_file=None
    )

    assert settings.project_worldbook_map == {"project-1": "worldbook-1"}

    with pytest.raises(ValidationError, match="JSON object"):
        Settings(OPENFIC_PROJECT_WORLDBOOKS="not-json", _env_file=None)


def test_http_transport_must_listen_on_loopback() -> None:
    with pytest.raises(ValidationError, match="HTTP_HOST"):
        Settings(
            OPENFIC_MCP_TRANSPORT="http",
            OPENFIC_MCP_HTTP_HOST="0.0.0.0",
            _env_file=None,
        )


@pytest.mark.parametrize("transport", ["sse", "websocket", ""])
def test_rejects_unknown_transports(transport: str) -> None:
    with pytest.raises(ValidationError, match="TRANSPORT"):
        Settings(OPENFIC_MCP_TRANSPORT=transport, _env_file=None)
