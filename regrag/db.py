from collections.abc import Iterator
from contextlib import contextmanager

import psycopg
from pgvector.psycopg import register_vector

from regrag.config import settings


@contextmanager
def get_conn() -> Iterator[psycopg.Connection]:
    """Open a connection; commit if the block succeeds, roll back if it raises."""
    with psycopg.connect(settings.database_url) as conn:
        register_vector(conn)  # teaches psycopg to send and receive vectors
        yield conn
