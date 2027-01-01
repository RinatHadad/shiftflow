from functools import lru_cache

from sqlalchemy import Engine, create_engine

from app.core.settings import secret


@lru_cache
def engine(readonly: bool = False) -> Engine:
    url = secret("MCP_DATABASE_URL" if readonly else "DATABASE_URL")
    options = "-c timezone=UTC -c lock_timeout=2000"
    if readonly:
        options += " -c default_transaction_read_only=on"
    return create_engine(
        url, hide_parameters=True, pool_pre_ping=True, connect_args={"options": options}
    )
