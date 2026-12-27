"""`pg_dump` and `pg_restore` as subprocesses (LLD "7. Background processes", Backup and Restore test;
F05-T04).

The connection goes through libpq's `PG*` environment variables, parsed from the database URL, never on the
command line, so the password isn't in the process list. A failed tool raises `PgToolError` with its name and
exit code only: its stderr can quote the server's messages, and the caller logs the error's class.
"""

import asyncio
import os
import re
from pathlib import Path

from sqlalchemy import make_url

PG_DUMP = "pg_dump"
PG_RESTORE = "pg_restore"
# The checkpointer's conversations (LLD "4. Data"): they expire in SESSION_TTL, so a dump leaves them out.
EXCLUDED_SCHEMA = "langgraph"
VERSION_LINE = re.compile(r"\(PostgreSQL\) (\d+)")
# How long `pg_dump` waits for a table's shared lock (a migration's or a VACUUM FULL's exclusive lock holds
# it) before it fails, instead of waiting out the step's deadline.
LOCK_WAIT_TIMEOUT_MS = 60_000


class PgToolError(Exception):
    """A tool that exited with an error; the message names the tool and its exit code, never its output."""


def pg_env(database_url: str) -> dict[str, str]:
    """libpq's variables for the URL's server, role, password and database (a `host=` query names a Unix
    socket)."""
    url = make_url(database_url)
    values = {
        "PGHOST": url.host or str(url.query.get("host", "")),
        "PGPORT": str(url.port) if url.port else "",
        "PGUSER": url.username or "",
        "PGPASSWORD": url.password or "",
        "PGDATABASE": url.database or "",
    }
    return {name: value for name, value in values.items() if value}


class PgTools:
    def __init__(self, database_url: str) -> None:
        self.database_url = database_url

    async def _run(self, tool: str, *args: str, database_url: str | None = None) -> str:
        """The tool's stdout; raises `PgToolError` on a failure to start or a non-zero exit."""
        # The parent's environment minus any libpq variable it holds, then the URL's.
        base = {name: value for name, value in os.environ.items() if not name.startswith("PG")}
        env = {**base, **pg_env(database_url or self.database_url)}
        try:
            process = await asyncio.create_subprocess_exec(
                tool,
                *args,
                env=env,
                stdin=asyncio.subprocess.DEVNULL,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
        except OSError as exc:
            raise PgToolError(f"{tool} could not start ({type(exc).__name__})") from exc
        try:
            out, _ = await process.communicate()
        except asyncio.CancelledError:
            # A deadline or a stop: the tool doesn't outlive the step.
            process.kill()
            await process.wait()
            raise
        if process.returncode != 0:
            raise PgToolError(f"{tool} exited with {process.returncode}")
        return out.decode(errors="replace")

    async def client_major(self) -> int:
        """`pg_dump`'s major version."""
        found = VERSION_LINE.search(await self._run(PG_DUMP, "--version"))
        if found is None:
            raise PgToolError(f"{PG_DUMP} --version gave no version")
        return int(found[1])

    async def dump(self, path: Path) -> None:
        """The database in the custom format, without the checkpointer's schema."""
        await self._run(
            PG_DUMP,
            "--format=custom",
            f"--exclude-schema={EXCLUDED_SCHEMA}",
            f"--lock-wait-timeout={LOCK_WAIT_TIMEOUT_MS}",
            f"--file={path}",
        )

    async def check(self, path: Path) -> None:
        """Raises unless `pg_restore` can read the dump's table of contents."""
        await self._run(PG_RESTORE, "--list", str(path))

    async def restore(self, path: Path, database_url: str) -> None:
        """Restores the dump into the database at `database_url` in one transaction, stopping at the first
        error: a failed restore leaves the database as it was, so it can be retried. Objects are owned by the
        restoring role, so a rebuild with another role name restores too."""
        await self._run(
            PG_RESTORE,
            "--single-transaction",
            "--exit-on-error",
            "--no-owner",
            f"--dbname={make_url(database_url).database}",
            str(path),
            database_url=database_url,
        )
