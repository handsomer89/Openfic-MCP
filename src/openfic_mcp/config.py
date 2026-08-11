"""Validated configuration for the standalone OpenFic MCP process."""

from __future__ import annotations

import ipaddress
import json
from functools import lru_cache
from urllib.parse import urlsplit

from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from .errors import ConfigurationError


def _is_loopback_host(host: str) -> bool:
    normalized = host.strip().strip("[]").lower()
    if normalized == "localhost":
        return True
    try:
        return ipaddress.ip_address(normalized).is_loopback
    except ValueError:
        return False


class Settings(BaseSettings):
    """Environment-backed settings; defaults are safe for personal local use."""

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", case_sensitive=False
    )

    base_url: str = Field("http://127.0.0.1:8000", validation_alias="OPENFIC_BASE_URL")
    api_prefix: str = Field("/api/v1", validation_alias="OPENFIC_API_PREFIX")
    transport: str = Field("stdio", validation_alias="OPENFIC_MCP_TRANSPORT")
    read_only: bool = Field(True, validation_alias="OPENFIC_MCP_READ_ONLY")
    write_scopes: str = Field("", validation_alias="OPENFIC_MCP_WRITE_SCOPES")
    project_worldbooks: str = Field("{}", validation_alias="OPENFIC_PROJECT_WORLDBOOKS")
    http_host: str = Field("127.0.0.1", validation_alias="OPENFIC_MCP_HTTP_HOST")
    http_port: int = Field(8765, validation_alias="OPENFIC_MCP_HTTP_PORT", ge=1, le=65535)
    connect_timeout: float = Field(2.0, validation_alias="OPENFIC_CONNECT_TIMEOUT", gt=0)
    read_timeout: float = Field(15.0, validation_alias="OPENFIC_READ_TIMEOUT", gt=0)
    write_timeout: float = Field(30.0, validation_alias="OPENFIC_WRITE_TIMEOUT", gt=0)
    log_level: str = Field("INFO", validation_alias="OPENFIC_MCP_LOG_LEVEL")
    log_file: str | None = Field(None, validation_alias="OPENFIC_MCP_LOG_FILE")
    allow_non_loopback: bool = Field(False, validation_alias="OPENFIC_ALLOW_NON_LOOPBACK")
    max_response_bytes: int = Field(10 * 1024 * 1024, gt=0)

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, value: str) -> str:
        parsed = urlsplit(value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("OPENFIC_BASE_URL must be an absolute http(s) URL")
        if parsed.username or parsed.password:
            raise ValueError("OPENFIC_BASE_URL must not contain credentials")
        if parsed.query or parsed.fragment:
            raise ValueError("OPENFIC_BASE_URL must not contain a query or fragment")
        return value.rstrip("/")

    @field_validator("api_prefix")
    @classmethod
    def validate_api_prefix(cls, value: str) -> str:
        normalized = value.strip()
        if not normalized.startswith("/"):
            raise ValueError("OPENFIC_API_PREFIX must start with '/'")
        if "?" in normalized or "#" in normalized:
            raise ValueError("OPENFIC_API_PREFIX must not contain a query or fragment")
        return normalized.rstrip("/") or "/"

    @field_validator("transport")
    @classmethod
    def validate_transport(cls, value: str) -> str:
        normalized = value.lower().strip()
        if normalized not in {"stdio", "http"}:
            raise ValueError("OPENFIC_MCP_TRANSPORT must be 'stdio' or 'http'")
        return normalized

    @field_validator("log_level")
    @classmethod
    def validate_log_level(cls, value: str) -> str:
        normalized = value.upper().strip()
        if normalized not in {"DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"}:
            raise ValueError("OPENFIC_MCP_LOG_LEVEL is not a valid logging level")
        return normalized

    @field_validator("write_scopes")
    @classmethod
    def validate_write_scopes(cls, value: str) -> str:
        allowed = {"projects", "volumes", "chapters", "characters", "notes", "worldbooks"}
        scopes = {item.strip().lower() for item in value.split(",") if item.strip()}
        unknown = scopes - allowed
        if unknown:
            names = ", ".join(sorted(unknown))
            raise ValueError(f"OPENFIC_MCP_WRITE_SCOPES contains unknown scopes: {names}")
        return ",".join(sorted(scopes))

    @field_validator("project_worldbooks")
    @classmethod
    def validate_project_worldbooks(cls, value: str) -> str:
        """Validate an explicit project-to-worldbook map without querying OpenFic.

        The upstream endpoint that looks up a worldbook by project creates one
        when missing, so this local mapping is deliberately opt-in.
        """
        try:
            parsed = json.loads(value)
        except json.JSONDecodeError as exc:
            raise ValueError("OPENFIC_PROJECT_WORLDBOOKS must be a JSON object.") from exc
        if not isinstance(parsed, dict) or not all(
            isinstance(project_id, str)
            and isinstance(worldbook_id, str)
            and project_id.strip()
            and worldbook_id.strip()
            for project_id, worldbook_id in parsed.items()
        ):
            raise ValueError(
                "OPENFIC_PROJECT_WORLDBOOKS must map non-empty project IDs to worldbook IDs."
            )
        normalized = {
            project_id.strip(): worldbook_id.strip()
            for project_id, worldbook_id in parsed.items()
        }
        return json.dumps(normalized, sort_keys=True)

    @model_validator(mode="after")
    def validate_local_only_defaults(self) -> Settings:
        hostname = urlsplit(self.base_url).hostname
        if hostname is None:  # guarded by validate_base_url; retains type safety.
            raise ValueError("OPENFIC_BASE_URL must contain a hostname")
        if not self.allow_non_loopback and not _is_loopback_host(hostname):
            raise ValueError(
                "OPENFIC_BASE_URL must resolve to a loopback host unless "
                "OPENFIC_ALLOW_NON_LOOPBACK=true"
            )
        if self.transport == "http" and not _is_loopback_host(self.http_host):
            raise ValueError("OPENFIC_MCP_HTTP_HOST must be a loopback host")
        return self

    @property
    def api_base_url(self) -> str:
        """The configured OpenFic API root, without a trailing slash."""
        return f"{self.base_url}{self.api_prefix}"

    @property
    def write_scope_set(self) -> frozenset[str]:
        return frozenset(scope for scope in self.write_scopes.split(",") if scope)

    @property
    def project_worldbook_map(self) -> dict[str, str]:
        """Return explicitly configured project-to-worldbook relationships."""
        parsed: dict[str, str] = json.loads(self.project_worldbooks)
        return parsed


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Load and cache settings once for the MCP process lifecycle."""
    try:
        # pydantic-settings reads validation aliases from the environment; mypy
        # incorrectly treats those aliases as required constructor parameters.
        return Settings()  # type: ignore[call-arg]
    except ValueError as exc:
        raise ConfigurationError(str(exc)) from exc
