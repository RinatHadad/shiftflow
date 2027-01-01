#!/usr/bin/env bash
# Run from a local clone with the default demo Compose stack. Only use the isolated test DB.
set -euo pipefail
cd "$(dirname "$0")/.."
set -a
source .env.example
MIGRATION_DATABASE_URL="$TEST_DATABASE_URL"
DATABASE_URL="${DATABASE_URL/@db:/@127.0.0.1:}"
DATABASE_URL="${DATABASE_URL/shiftflow_db/shiftflow_test}"
MCP_DATABASE_URL="${MCP_DATABASE_URL/@db:/@127.0.0.1:}"
MCP_DATABASE_URL="${MCP_DATABASE_URL/shiftflow_db/shiftflow_test}"
MCP_SERVER_URL=http://127.0.0.1:18001/mcp
set +a
case "$MIGRATION_DATABASE_URL $DATABASE_URL" in
  *"@localhost:5432/shiftflow_test "*"@127.0.0.1:5432/shiftflow_test") ;;
  *) echo "Expected local shiftflow_test URLs" >&2; exit 1;;
esac
cd backend
uv sync --frozen --python 3.12
export PATH="$PWD/.venv/bin:$PATH"
ruff check
ruff format --check
mypy
alembic upgrade head
python -m seeds.run
python -m pytest -q
cd ../frontend
npm ci --no-audit --no-fund
npm run check
npm test
npm run build
