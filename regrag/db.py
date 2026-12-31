from collections.abc import Iterator
from contextlib import contextmanager

import psycopg
from pgvector.psycopg import register_vector

from regrag.config import settings


@contextmanager
def get_conn(tenant_id: str | None = None) -> Iterator[psycopg.Connection]:
    """Open a connection for one tenant; commit if the block succeeds, roll back if it raises.

    Row-level security then shows and accepts only that tenant's rows.
    """
    with psycopg.connect(settings.database_url) as conn:
        register_vector(conn)  # teaches psycopg to send and receive vectors
        # is_local=true: the setting lasts only until this transaction ends,
        # so a reused connection can never carry one tenant's id into another's work.
        conn.execute("SELECT set_config('app.tenant_id', %s, true)",
                     (tenant_id or settings.default_tenant,))
        yield conn