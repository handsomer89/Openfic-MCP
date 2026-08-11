# Release checklist

- [ ] `uv lock --locked` succeeds and `uv.lock` is committed.
- [ ] `uv run ruff check .`, `uv run mypy src`, and `uv run pytest` pass.
- [ ] Contract tests cover expected successes and HTTP error mapping.
- [ ] Client configuration examples work using stdio.
- [ ] Default configuration remains loopback-only and read-only.
- [ ] Logs do not include chapter bodies, credentials, or environment values.
- [ ] Compatibility matrix and changelog are updated.
- [ ] No files in `D:\program\openfic` were changed.
