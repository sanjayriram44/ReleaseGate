#!/usr/bin/env bash
# Validation for Q7.3 (CI stage F): a hung api is detected and restarted by deploy/autoheal.sh.
# Freezes the api's server process with SIGSTOP (it keeps running but answers nothing, like a
# deadlock), waits for Docker's healthcheck to mark the container unhealthy, runs autoheal once,
# and checks /health answers again. Prints the two times; fails after the given limits.
# Usage: bash scripts/check_autoheal.sh [base_url]   (default http://localhost:8080)
set -euo pipefail

cd "$(dirname "$0")/.."
url="${1:-http://localhost:8080}"
api="$(docker compose ps -q api)"
health() { docker inspect -f '{{.State.Health.Status}}' "$api"; }

curl -fsS --max-time 5 "$url/health" >/dev/null
# Sent by the daemon, not from inside the container: the kernel ignores SIGSTOP sent to a PID
# namespace's init (uvicorn is PID 1) from within that namespace.
docker kill --signal=STOP "$api" >/dev/null
start=$(date +%s)
if curl -fsS --max-time 5 "$url/health" >/dev/null 2>&1; then
  echo "FAIL: the frozen api still answers" >&2
  exit 1
fi

until [ "$(health)" = "unhealthy" ]; do
  if [ $(($(date +%s) - start)) -gt 180 ]; then
    echo "FAIL: not marked unhealthy within 180 s (status: $(health))" >&2
    exit 1
  fi
  sleep 2
done
detected=$(($(date +%s) - start))

bash deploy/autoheal.sh
until curl -fsS --max-time 5 "$url/health" >/dev/null 2>&1; do
  if [ $(($(date +%s) - start)) -gt $((detected + 90)) ]; then
    echo "FAIL: /health not answering within 90 s of the restart" >&2
    exit 1
  fi
  sleep 1
done
recovered=$(($(date +%s) - start))

echo "PASS: hang marked unhealthy after ${detected} s; answering again ${recovered} s after the hang"
echo "(on the VM, cron runs autoheal every 2 minutes, which adds up to 120 s before the restart)"
