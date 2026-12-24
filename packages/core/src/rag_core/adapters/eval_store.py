"""The eval harness's reads of a corpus version and its writes of a run (LLD "6.12 Eval run")."""

import json
from collections.abc import Sequence
from dataclasses import asdict

from sqlalchemy import text

from rag_core.adapters.postgres import Database
from rag_core.ports import ChunkSource, EvalResultRow, EvalRunRow, Fingerprints

SOURCES = text("""
SELECT c.id, d.doc_key, d.lang, c.content FROM chunks c JOIN documents d ON d.id = c.document_id
WHERE c.corpus_version = :v AND c.id = ANY(:ids)
""")

LANGS = text("SELECT doc_key, lang FROM documents WHERE corpus_version = :v AND doc_key = ANY(:keys)")

INSERT_RUN = text("""
INSERT INTO eval_runs (corpus_version, model_config_version, run_kind, dataset, metrics, passed, judge_model,
                       app_env, fingerprints)
VALUES (:corpus_version, :model_config_version, :run_kind, :dataset, CAST(:metrics AS jsonb), :passed,
        :judge_model, :app_env, CAST(:fingerprints AS jsonb))
RETURNING id
""")

INSERT_RESULT = text("""
INSERT INTO eval_results (eval_run_id, dataset, question_id, lang, layer, career_fact, passed, reason,
                          expected, answer, scores, question, public_ok_expected, guard_layer_ended,
                          guard_layer_expected)
VALUES (:run_id, :dataset, :question_id, :lang, :layer, :career_fact, :passed, :reason, :expected, :answer,
        CAST(:scores AS jsonb), :question, :public_ok_expected, :guard_layer_ended, :guard_layer_expected)
""")

# Only a passing run of that same version, and only onto a candidate (LLD "6.1 Corpus version").
LINK = text("""
UPDATE corpus_versions v SET eval_run_id = r.id
FROM eval_runs r
WHERE v.version = :v AND v.status = 'candidate' AND r.id = :run_id AND r.passed AND r.corpus_version = :v
""")


def _json(fingerprints: Fingerprints | None) -> str | None:
    """`eval_runs.fingerprints` (LLD "4. Data"): `{"ruler": ..., "cases": {...}}`, or null."""
    if fingerprints is None:
        return None
    return json.dumps({"ruler": fingerprints.ruler, "cases": dict(fingerprints.cases)})


class PgEvalStore:
    def __init__(self, db: Database) -> None:
        self.db = db

    async def sources(self, version: int, chunk_ids: Sequence[int]) -> dict[int, ChunkSource]:
        if not chunk_ids:
            return {}
        async with self.db.engine.connect() as conn:
            found = await conn.execute(SOURCES, {"v": version, "ids": list(chunk_ids)})
            return {r.id: ChunkSource(r.doc_key, r.lang, r.content) for r in found}

    async def document_langs(self, version: int, doc_keys: Sequence[str]) -> dict[str, str]:
        if not doc_keys:
            return {}
        async with self.db.engine.connect() as conn:
            found = await conn.execute(LANGS, {"v": version, "keys": list(doc_keys)})
            return {r.doc_key: r.lang for r in found}

    async def record(self, run: EvalRunRow, results: Sequence[EvalResultRow]) -> int:
        async with self.db.engine.begin() as conn:
            # `vars`, not `asdict`: a shallow copy; `asdict` would deep-copy the fingerprints' read-only map.
            values = {
                **vars(run),
                "metrics": json.dumps(run.metrics),
                "fingerprints": _json(run.fingerprints),
            }
            run_id = int(await conn.scalar(INSERT_RUN, values))
            if results:
                await conn.execute(
                    INSERT_RESULT,
                    [{**asdict(r), "run_id": run_id, "scores": json.dumps(r.scores)} for r in results],
                )
        return run_id

    async def link(self, version: int, run_id: int) -> bool:
        async with self.db.engine.begin() as conn:
            result = await conn.execute(LINK, {"v": version, "run_id": run_id})
        return result.rowcount == 1
