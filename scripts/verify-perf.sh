#!/usr/bin/env bash
# Run after installing backend dependencies. No requests to a live application.
set -euo pipefail
cd "$(dirname "$0")/.."
if docker compose version >/dev/null 2>&1; then
  compose=(docker compose)
else
  compose=(docker-compose)
fi
compose+=(--env-file .env.example -p "shiftflow_perf_$$" -f docker-compose.yml -f backend/tests/perf/compose.yaml)
set -a
source .env.example
DATABASE_URL="${DATABASE_URL/shiftflow_db/shiftflow_test}"
MIGRATION_DATABASE_URL="${MIGRATION_DATABASE_URL/shiftflow_db/shiftflow_test}"
set +a
cleanup(){ "${compose[@]}" down; }
trap cleanup EXIT
"${compose[@]}" up -d --build --wait backend
if command -v node >/dev/null; then
  node -e 'const os=require("node:os"); console.log("Host",os.type(),os.release(),os.arch(),os.cpus()[0]?.model,"RAM="+os.totalmem(),"bytes")'
else
  echo "Record your operating system, CPU and physical memory alongside these timings."
fi
docker info --format 'Docker {{.ServerVersion}} {{.Architecture}} CPU={{.NCPU}} RAM={{.MemTotal}} bytes'
export DATABASE_URL="${DATABASE_URL/@db:5432/@127.0.0.1:15433}"
(
  cd backend
  SHIFTFLOW_PERF=1 .venv/bin/python -m pytest tests/perf -m perf -q -s --tb=short
)
