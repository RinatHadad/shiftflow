#!/bin/sh
set -eu
migrate() { alembic upgrade head; }
seed() { python -m seeds.run; }
serve() { exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers "${WORKER_PROCESSES:-1}" --no-access-log; }
migrate
unset MIGRATION_DATABASE_URL
seed
unset SEED_ACCOUNT_PASSWORD
serve
