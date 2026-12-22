FROM python:3.10-slim

WORKDIR /app

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

COPY pyproject.toml README.md ./
COPY src ./src
COPY data ./data

RUN uv sync --no-dev

EXPOSE 8000

CMD ["uv", "run", "uvicorn", "dental_ai.main:app", "--host", "0.0.0.0", "--port", "8000"]
