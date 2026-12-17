import os

from sqlalchemy import create_engine

from alembic import context

with create_engine(
    os.environ["MIGRATION_DATABASE_URL"], hide_parameters=True
).connect() as connection:
    context.configure(connection=connection)
    with context.begin_transaction():
        context.run_migrations()
