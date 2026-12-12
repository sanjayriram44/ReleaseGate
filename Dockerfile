FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv

ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PYTHONUNBUFFERED=1 \
    DB_PATH=/data/releasegate.db PORT=8080 TESTER_FIXTURES_DIR=/srv/fixtures

WORKDIR /srv
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project
COPY app ./app
# /test/run self-test uses the shared check suite and fixtures.
COPY tester ./tester
COPY fixtures/*.json ./fixtures/
# Our test suite's app/ line coverage, quoted by /test/report only if runtime measurement is off.
COPY .coverage-baseline ./

# Non-root user; /data is the persistent volume mount point for the SQLite file.
RUN useradd --system --uid 10001 app && mkdir /data && chown app /data
USER app
VOLUME /data

# Commit the image is built from, reported by /health (deploy/gcp.sh passes it).
ARG GIT_SHA=unknown
ENV GIT_SHA=${GIT_SHA}

EXPOSE 8080
# app/request_log.py writes one JSON line per request, so uvicorn's access log is off.
CMD ["sh", "-c", "exec /srv/.venv/bin/uvicorn app.main:create_app --factory --host 0.0.0.0 --port ${PORT} --no-access-log"]
