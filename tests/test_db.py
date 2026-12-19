import numpy as np

from regrag.db import get_conn


def test_pgvector_works():
    v = np.array([1.0, 0.0])
    with get_conn() as conn:
        distance = conn.execute("SELECT %s <=> %s", (v, v)).fetchone()[0]
    assert distance == 0


def test_opposite_direction_is_far():
    a, b = np.array([1.0, 0.0]), np.array([-1.0, 0.0])
    with get_conn() as conn:
        distance = conn.execute("SELECT %s <=> %s", (a, b)).fetchone()[0]
    assert distance == 2


def test_tables_exist():
    with get_conn() as conn:
        rows = conn.execute(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"
        ).fetchall()
    assert {"documents", "pages", "chunks"} <= {r[0] for r in rows}
