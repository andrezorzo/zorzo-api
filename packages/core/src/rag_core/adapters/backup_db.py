"""What the backup job reads of the server and of a database (LLD "7. Background processes", Backup and
Restore test; F05-T04): the server's version, the restore test's scratch database, and the checks of a
restored database.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

import psycopg
from psycopg import sql
from sqlalchemy import make_url

from rag_core.adapters.postgres import DEAD_SOCKET_ARGS, conninfo

SERVER_VERSION_NUM_PER_MAJOR = 10_000  # `server_version_num` is major * 10000 + minor since Postgres 10
SYSTEM_SCHEMAS = ("pg_catalog", "information_schema", "pg_toast")
PUBLIC_SCHEMA = "public"
DROP_DATABASE = sql.SQL("DROP DATABASE IF EXISTS {} WITH (FORCE)")  # ends any session still on it
CREATE_DATABASE = sql.SQL("CREATE DATABASE {}")
TABLES = """
SELECT table_schema, table_name FROM information_schema.tables
WHERE table_type = 'BASE TABLE' AND table_schema <> ALL(%s) AND table_schema NOT LIKE 'pg_temp%%'
"""
ACTIVE_VERSIONS = """
SELECT v.version,
       (SELECT count(*) FROM documents d WHERE d.corpus_version = v.version),
       (SELECT count(*) FROM chunks c WHERE c.corpus_version = v.version)
FROM corpus_versions v WHERE v.status = 'active' ORDER BY v.version
"""
# One chunk of the version, then its nearest neighbour by the search's own operator (cosine distance, the
# HNSW index's), within the version: the vectors and their index came back. A chunk of the version with the
# same vector (a repeated text) is as near: it counts as the probe.
# pgvector 0.8's iterative index scan, in strict order: the nearest row in the version, by exact distance. The
# setting stays on the restored database's own connection.
ITERATIVE_SCAN = "SET hnsw.iterative_scan = strict_order"
NEAREST_IS_ITSELF = """
WITH probe AS (SELECT id, embedding FROM chunks WHERE corpus_version = %(v)s ORDER BY id LIMIT 1)
SELECT probe.id, nearest.id, nearest.embedding = probe.embedding
FROM probe CROSS JOIN LATERAL (
    SELECT c.id, c.embedding FROM chunks c WHERE c.corpus_version = %(v)s
    ORDER BY c.embedding <=> probe.embedding LIMIT 1
) AS nearest
"""


class RestoredDatabase:
    """One connection to a restored database, for the restore test's reads."""

    def __init__(self, conn: psycopg.AsyncConnection[Any]) -> None:
        self.conn = conn

    async def active_versions(self) -> list[tuple[int, int, int]]:
        """Each active corpus version with its documents and chunks."""
        rows = await (await self.conn.execute(ACTIVE_VERSIONS)).fetchall()
        return [(int(v), int(documents), int(chunks)) for v, documents, chunks in rows]

    async def nearest_is_itself(self, version: int) -> bool:
        """Whether the nearest neighbour of the version's first chunk, searched in the version, is that
        chunk."""
        # As the search does (PgCorpusStore.search): the HNSW scan goes on until a row passes the version
        # filter, so the other versions' chunks (a reused embedding among them) can't fill the candidates.
        await self.conn.execute(ITERATIVE_SCAN)
        row = await (await self.conn.execute(NEAREST_IS_ITSELF, {"v": version})).fetchone()
        return row is not None and (row[0] == row[1] or bool(row[2]))

    async def row_counts(self, tables: set[str]) -> dict[str, int]:
        """Each `public` table's row count."""
        counts = {}
        for name in tables:
            query = sql.SQL("SELECT count(*) FROM {}").format(sql.Identifier(PUBLIC_SCHEMA, name))
            row = await (await self.conn.execute(query)).fetchone()
            assert row is not None
            counts[name] = int(row[0])
        return counts


@asynccontextmanager
async def _connect(url: str) -> AsyncIterator[psycopg.AsyncConnection[Any]]:
    async with await psycopg.AsyncConnection.connect(
        conninfo(url), autocommit=True, **DEAD_SOCKET_ARGS
    ) as conn:
        yield conn


class PostgresBackupDatabase:
    """The server the backup job dumps: its version, its tables, and the scratch database of the restore test,
    created and dropped beside the live one."""

    def __init__(self, database_url: str) -> None:
        self.database_url = database_url

    @property
    def name(self) -> str:
        return make_url(self.database_url).database or ""

    def url_for(self, name: str) -> str:
        """The live URL with another database name."""
        return make_url(self.database_url).set(database=name).render_as_string(hide_password=False)

    async def server_major(self) -> int:
        async with _connect(self.database_url) as conn:
            row = await (await conn.execute("SHOW server_version_num")).fetchone()
        assert row is not None
        return int(row[0]) // SERVER_VERSION_NUM_PER_MAJOR

    async def recreate(self, name: str) -> None:
        """The database `name`, empty: dropped first if a crashed run left it, ending any session on it."""
        async with _connect(self.database_url) as conn:
            await conn.execute(DROP_DATABASE.format(sql.Identifier(name)))
            await conn.execute(CREATE_DATABASE.format(sql.Identifier(name)))

    async def drop(self, name: str) -> None:
        """Drops the database if it exists, ending any session still on it."""
        async with _connect(self.database_url) as conn:
            await conn.execute(DROP_DATABASE.format(sql.Identifier(name)))

    async def tables(self, url: str) -> set[tuple[str, str]]:
        """Every user table, as (schema, name)."""
        async with _connect(url) as conn:
            rows = await (await conn.execute(TABLES, (list(SYSTEM_SCHEMAS),))).fetchall()
        return {(str(schema), str(name)) for schema, name in rows}

    @asynccontextmanager
    async def restored(self, url: str) -> AsyncIterator[RestoredDatabase]:
        """One connection to the database at `url` for the restore test's reads."""
        async with _connect(url) as conn:
            yield RestoredDatabase(conn)
