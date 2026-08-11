# Standalone, stdio-first OpenFic MCP image.
FROM python:3.12-slim

WORKDIR /app

# Copy dependency metadata and the package source before resolving the locked
# environment.  The image intentionally contains no OpenFic source or data.
COPY pyproject.toml uv.lock README.md ./
COPY src ./src

RUN pip install --no-cache-dir uv \
    && uv sync --frozen --no-dev

ENV PATH="/app/.venv/bin:${PATH}" \
    PYTHONUNBUFFERED=1

# MCP protocol traffic uses stdin/stdout.  Do not add an EXPOSE instruction.
ENTRYPOINT ["openfic-mcp"]
