FROM python:3.12-slim AS builder

WORKDIR /back_end

ENV POETRY_VIRTUALENVS_CREATE=false \
    POETRY_NO_INTERACTION=1 

RUN pip install --no-cache-dir "poetry==2.4.1"

COPY pyproject.toml poetry.lock ./
RUN poetry sync --no-dev

FROM python:3.12-slim 

WORKDIR /back_end

ENV path="/back_end/.venv/bin:$PATH" \
    PYTHONPATH="/back_end" \
    PYTHONUNBUFFERED=1 

RUN useradd --system --uid 10001 --no-create-home app && chown app /back_end

COPY --from=builder /back_end/.venv ./.venv
COPY src ./src
COPY migrations ./migrations
COPY alembic.ini ./

USER app

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=3)"]

CMD ["fastapi", "run", "src/backend_workpal/main.py", "--host", "0.0.0.0", "--port", "8000"]