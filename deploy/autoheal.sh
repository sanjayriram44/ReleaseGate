#!/usr/bin/env bash
# Restart any ReleaseGate container that Docker reports "unhealthy" (Q7.1 F1, Q7.3).
# Docker's restart policies act only when a container exits, so a hung process that keeps
# running is never restarted on its own. Each container's healthcheck polls /health every 15 s
# and turns "unhealthy" after 3 failures in a row; this script, run every 2 minutes by
# deploy/releasegate-autoheal.cron, then restarts it. Data is on the named volume, so a restart
# keeps it (AC-10); the in-memory test clock and per-session coverage are lost.
set -euo pipefail

cd "$(dirname "$0")/.."
for id in $(docker compose ps -q); do
  status="$(docker inspect -f '{{if .State.Health}}{{.State.Health.Status}}{{end}}' "$id")"
  if [ "$status" = "unhealthy" ]; then
    name="$(docker inspect -f '{{.Name}}' "$id")"
    echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) restarting ${name#/} (unhealthy)"
    docker restart "$id" >/dev/null
  fi
done
