"""Conexao com o banco PostgreSQL."""

from collections.abc import Iterator
from contextlib import contextmanager

import psycopg
from psycopg import Connection

from modernizer.settings import settings


@contextmanager
def get_connection() -> Iterator[Connection]:
    """Abre uma conexao com PostgreSQL e garante o fechamento ao final."""

    connection = psycopg.connect(settings.database_url)
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
