# Compatibility

The server communicates only with OpenFic's public HTTP API. Supported paths are centralized in
`src/openfic_mcp/client/endpoints.py`; no OpenFic Python modules or SQLite files are used.

| MCP version | Verified OpenFic version | Status |
| --- | --- | --- |
| 0.1.x | 0.9.2 | Planned support |
| 0.1.x | 0.0.0 (health endpoint version) | Observed read-only support; writes disabled |

On startup or the first health request, the server probes `GET /api/v1/health`. A known compatible
version enables normal operation. An unknown patch version may use read operations but should be
treated cautiously for writes. An incompatible version retains health reporting but blocks normal
tools with an actionable compatibility error.

## Upgrade runbook

1. Record the current OpenFic commit and server version.
2. Upgrade OpenFic normally; do not copy MCP files into its repository.
3. Run `scripts/check-openfic.ps1` and the MCP unit/contract tests.
4. Confirm required OpenAPI paths and response shapes.
5. Update this matrix and regenerate `uv.lock` only after the checks pass.

If the upstream contract changes, adapt only the MCP HTTP adapter and tests. Do not modify OpenFic
as a compatibility workaround.
