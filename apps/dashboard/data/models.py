"""Schema owner for the whole system (LLD "Data").

The API and ingest reflect these tables at startup and write SQL against them, so every default that
matters to them is a database default (`db_default`), not a Python-side one.
"""

from django.contrib.postgres.functions import RandomUUID
from django.contrib.postgres.indexes import GinIndex
from django.contrib.postgres.search import SearchVectorField
from django.db import models
from django.db.models import OuterRef, Q
from django.db.models.functions import Now
from pgvector.django import HnswIndex, VectorField

# How a tool call ended, on its span (`step` `tool`); every other span has no status.
TOOL_STATUSES = ("ok", "empty", "unavailable", "refused")
TOOL_STEP = "tool"
OUTCOMES = ("answered", "abstained", "declined", "blocked", "degraded", "cached", "error")
# The API's gateway state (F02-T07): its modes and a degraded mode's reasons, and its single row's id.
GATEWAY_MODES = ("normal", "degraded")
GATEWAY_REASONS = ("models_unavailable", "budget_exhausted", "quota_exhausted")
GATEWAY_STATE_ID = 1
# Every candidate embedding model has 1024 dimensions (LLD "Open questions"), so a model change is a
# re-ingest, not a migration.
EMBEDDING_DIM = 1024
# The guard layers (LLD "3. Security"), written out here: the dashboard never imports the core (ADR 0015).
GUARD_LAYERS = ("L0", "L1", "L2", "L3", "L4", "L5", "L6")
# A project's status (LLD "6.1 Corpus version"), the core's values written out here like the guard layers.
DOCUMENT_STATUSES = ("active", "maintained", "paused", "archived")
# The corpus version visitors are served (LLD "6.1 Corpus version"); ingest writes its own copy of the value,
# since the apps share no code (ADR 0015).
ACTIVE_VERSION = "active"
# The statuses of a version a run let go live (LLD "6.1 Corpus version").
WENT_LIVE = (ACTIVE_VERSION, "retired")


def _in(field: str, values: tuple[str, ...]) -> Q:
    return Q(**{f"{field}__in": values})


class CorpusVersionQuerySet(models.QuerySet["CorpusVersion"]):
    def went_live_with(self, run: OuterRef) -> "CorpusVersionQuerySet":
        """The versions the outer `run` let go live: whose `eval_run_id` it is, `active` or `retired`."""
        return self.filter(eval_run=run, status__in=WENT_LIVE)


class CorpusVersion(models.Model):
    version = models.BigAutoField(primary_key=True)
    status = models.TextField(db_default="candidate")
    embed_model_tag = models.TextField()
    created_at = models.DateTimeField(db_default=Now())
    activated_at = models.DateTimeField(null=True)
    eval_run = models.ForeignKey("EvalRun", null=True, on_delete=models.SET_NULL, related_name="+")

    objects = CorpusVersionQuerySet.as_manager()

    class Meta:
        db_table = "corpus_versions"
        constraints = [
            models.CheckConstraint(
                condition=_in("status", ("candidate", ACTIVE_VERSION, "retired", "rejected")),
                name="corpus_versions_status_check",
            ),
            models.UniqueConstraint(
                fields=["status"], condition=Q(status=ACTIVE_VERSION), name="corpus_versions_one_active"
            ),
        ]


class Document(models.Model):
    corpus_version = models.ForeignKey(CorpusVersion, on_delete=models.CASCADE, db_column="corpus_version")
    doc_key = models.TextField()
    title = models.TextField()
    kind = models.TextField()
    lang = models.TextField()
    authority = models.SmallIntegerField()
    source_url = models.TextField(null=True)
    updated = models.DateField(null=True)
    hash = models.TextField()
    # A project's status from the front matter; null for a document that isn't a project (LLD "4. Data").
    status = models.TextField(null=True)

    class Meta:
        db_table = "documents"
        # `kind` and `lang` are the domain's (domain.yaml) and have no check here: the database can't know the
        # domain, so the ingest, the only writer, checks them (LLD "4. Data"). `status` is the core's.
        constraints = [
            models.CheckConstraint(
                condition=Q(authority__gte=1, authority__lte=3), name="documents_authority_check"
            ),
            models.CheckConstraint(
                condition=Q(status__isnull=True) | Q(status__in=DOCUMENT_STATUSES),
                name="documents_status_check",
            ),
            models.UniqueConstraint(fields=["corpus_version", "doc_key"], name="documents_version_doc_key"),
        ]


class Chunk(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE)
    corpus_version = models.ForeignKey(CorpusVersion, on_delete=models.CASCADE, db_column="corpus_version")
    heading_path = models.TextField()
    content = models.TextField()
    tokens = models.IntegerField()
    hash = models.TextField()
    embedding = VectorField(dimensions=EMBEDDING_DIM)
    # Built by ingest with the document language's text search configuration (LLD "Data").
    tsv = SearchVectorField()

    class Meta:
        db_table = "chunks"
        constraints = [models.UniqueConstraint(fields=["corpus_version", "hash"], name="chunks_version_hash")]
        indexes = [
            HnswIndex(name="chunks_embedding_hnsw", fields=["embedding"], opclasses=["vector_cosine_ops"]),
            GinIndex(name="chunks_tsv_gin", fields=["tsv"]),
        ]


class PublicTrace(models.Model):
    id = models.UUIDField(primary_key=True, db_default=RandomUUID())
    created_at = models.DateTimeField(db_default=Now(), db_index=True)
    expires_at = models.DateTimeField(db_index=True)
    outcome = models.TextField()
    intent = models.TextField(null=True)
    lang = models.TextField(null=True)
    corpus_version = models.BigIntegerField(null=True)
    model_config_version = models.TextField(null=True)
    latency_ms = models.IntegerField(null=True)
    cost_usd = models.DecimalField(max_digits=10, decimal_places=6, db_default=0)
    public_ok = models.BooleanField(db_default=False)
    removed_at = models.DateTimeField(null=True)
    payload = models.JSONField(db_default={})
    # HMAC-SHA256(SALT_SEED, session) as lowercase hex, written by the API; null on rows written before it
    # (LLD "4. Data", `public_traces`).
    session_hash = models.TextField(null=True)

    class Meta:
        db_table = "public_traces"
        constraints = [
            models.CheckConstraint(condition=_in("outcome", OUTCOMES), name="public_traces_outcome_check")
        ]


class AnswerCache(models.Model):
    question_scrubbed = models.TextField()
    lang = models.TextField()
    corpus_version = models.ForeignKey(CorpusVersion, on_delete=models.CASCADE, db_column="corpus_version")
    model_config_version = models.TextField()
    answer = models.JSONField()
    trace = models.ForeignKey(PublicTrace, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(db_default=Now())
    expires_at = models.DateTimeField()
    hits = models.IntegerField(db_default=0)
    embedding = VectorField(dimensions=EMBEDDING_DIM)

    class Meta:
        db_table = "answer_cache"
        indexes = [
            HnswIndex(
                name="answer_cache_embedding_hnsw", fields=["embedding"], opclasses=["vector_cosine_ops"]
            ),
            # For the retention job's `answer_cache` step; the lookup still goes through the HNSW index.
            models.Index(fields=["expires_at"], name="answer_cache_expires_at"),
        ]


class TraceSpan(models.Model):
    trace = models.ForeignKey(PublicTrace, on_delete=models.CASCADE)
    step = models.TextField()
    started_at = models.DateTimeField()
    latency_ms = models.IntegerField()
    model = models.TextField(null=True)
    provider = models.TextField(null=True)
    fallback_reason = models.TextField(null=True)
    tokens_in = models.IntegerField(null=True)
    tokens_out = models.IntegerField(null=True)
    cost_usd = models.DecimalField(max_digits=10, decimal_places=6, db_default=0)
    # A tool span (`step` `tool`, LLD "4. Data"); null on every other span.
    tool = models.TextField(null=True)
    argument = models.TextField(null=True)
    status = models.TextField(null=True)
    cache_hit = models.BooleanField(null=True)
    fetched_at = models.DateTimeField(null=True)

    class Meta:
        db_table = "trace_spans"
        constraints = [
            models.CheckConstraint(
                condition=Q(status__isnull=True) | _in("status", TOOL_STATUSES),
                name="trace_spans_tool_status_check",
            ),
            models.CheckConstraint(
                condition=Q(step=TOOL_STEP, status__isnull=False)
                | (~Q(step=TOOL_STEP) & Q(status__isnull=True)),
                name="trace_spans_tool_span_check",
            ),
        ]


class TraceRemoval(models.Model):
    trace = models.ForeignKey(PublicTrace, on_delete=models.CASCADE)
    removed_at = models.DateTimeField(db_default=Now())
    reason = models.TextField(null=True)
    # The admin user's name of who ran "remove from public view": text, not a key to `auth_user`, so the
    # record outlives the account; null on rows written before it (LLD "4. Data", `trace_removals`).
    removed_by = models.TextField(null=True)

    class Meta:
        db_table = "trace_removals"


class QuestionLog(models.Model):
    trace = models.ForeignKey(PublicTrace, null=True, on_delete=models.SET_NULL)
    created_at = models.DateTimeField(db_default=Now())
    question_scrubbed = models.TextField()
    intent = models.TextField(null=True)
    outcome = models.TextField()

    class Meta:
        db_table = "questions_log"
        # For the retention job's `questions_log` step.
        indexes = [models.Index(fields=["created_at"], name="questions_log_created_at")]
        constraints = [
            models.CheckConstraint(condition=_in("outcome", OUTCOMES), name="questions_log_outcome_check")
        ]


class DefenseEvent(models.Model):
    created_at = models.DateTimeField(db_default=Now(), db_index=True)
    trace_id = models.UUIDField(null=True)
    layer = models.TextField()
    category = models.TextField()
    action = models.TextField()
    example_scrubbed = models.TextField(null=True)

    class Meta:
        db_table = "defense_events"


class LogEvent(models.Model):
    at = models.DateTimeField(db_default=Now(), db_index=True)
    level = models.TextField()
    source = models.TextField()
    component = models.TextField()
    event = models.TextField()
    trace = models.ForeignKey(PublicTrace, null=True, on_delete=models.SET_NULL)
    fields = models.JSONField(db_default={})

    class Meta:
        db_table = "log_events"
        constraints = [
            models.CheckConstraint(
                condition=_in("level", ("debug", "info", "warning", "error")), name="log_events_level_check"
            ),
            models.CheckConstraint(
                condition=_in("source", ("app", "langsmith")), name="log_events_source_check"
            ),
        ]


class RateBucket(models.Model):
    key = models.TextField(primary_key=True)
    tokens = models.FloatField()
    refilled_at = models.DateTimeField()

    class Meta:
        db_table = "rate_buckets"
        # No index on `refilled_at` (F02-T31, decision 1): each night's retention deletes about half the
        # table, where a scan is the cheaper plan, and every take updates `refilled_at`, so an index would
        # turn each take into a non-HOT update.


class BudgetDay(models.Model):
    day = models.DateField(primary_key=True)
    cost_usd = models.DecimalField(max_digits=10, decimal_places=6, db_default=0)
    requests = models.IntegerField(db_default=0)
    paid_disabled_at = models.DateTimeField(null=True)
    degraded_at = models.DateTimeField(null=True)

    class Meta:
        db_table = "budget_daily"


class EvalRun(models.Model):
    created_at = models.DateTimeField(db_default=Now())
    corpus_version = models.BigIntegerField()
    model_config_version = models.TextField()
    run_kind = models.TextField()
    # The eval set's name and version: `<domain>@<first 12 hex of the SHA-256 of its dataset files>`.
    dataset = models.TextField()
    metrics = models.JSONField()  # each metric per language, with its target and verdict (LLD "6.12")
    passed = models.BooleanField()
    judge_model = models.TextField()  # the eval judge, `<provider>/<model>` [params] (F01-T11, F02-T43)
    app_env = models.TextField()  # where the run ran: a `local` run never activates a version (F01-T11)
    # F05-T31: the eval set as the run measured it, `{"ruler": <12 hex>, "cases": {"<dataset>/<id>": <12
    # hex>}}` (LLD "6.12 Eval run", "Short run"); null in rows stored before, with no default so older images
    # still insert.
    fingerprints = models.JSONField(null=True)

    class Meta:
        db_table = "eval_runs"
        constraints = [
            models.CheckConstraint(
                condition=_in("run_kind", ("pre_release", "nightly", "short")),
                name="eval_runs_run_kind_check",
            ),
            models.CheckConstraint(
                condition=_in("app_env", ("local", "production")), name="eval_runs_app_env_check"
            ),
        ]


class EvalResult(models.Model):
    eval_run = models.ForeignKey(EvalRun, on_delete=models.CASCADE)
    dataset = models.TextField()  # one of the six dataset names (F01-T11)
    question_id = models.TextField()
    lang = models.TextField()
    layer = models.TextField()
    career_fact = models.BooleanField(db_default=False)
    passed = models.BooleanField()
    reason = models.TextField(null=True)
    expected = models.TextField(null=True)
    answer = models.TextField(null=True)
    scores = models.JSONField(db_default={})  # the case's metric values for its layer
    # F03-T02: the question as asked (the last turn's in `multi_turn`) and, in `public_view` rows only, the
    # case's expected `public_ok`; null in rows stored before, with no default so older images still insert.
    question = models.TextField(null=True)
    public_ok_expected = models.BooleanField(null=True)
    # F04-T07: the guard layer the case's run ended at, on `end_to_end` rows, and the case's expected one, on
    # an `adversarial` case's rows (LLD "6.12 Eval run", "Expected layer"); null otherwise and in rows stored
    # before, with no default so older images still insert.
    guard_layer_ended = models.TextField(null=True)
    guard_layer_expected = models.TextField(null=True)

    class Meta:
        db_table = "eval_results"
        constraints = [
            # One row per case and layer (F01-T11).
            models.UniqueConstraint(
                fields=["eval_run", "dataset", "question_id", "layer"], name="eval_results_run_case_layer"
            ),
            models.CheckConstraint(
                condition=_in("layer", ("retrieval", "generation", "end_to_end")),
                name="eval_results_layer_check",
            ),
            *(
                models.CheckConstraint(condition=_in(field, GUARD_LAYERS), name=f"eval_results_{field}_check")
                for field in ("guard_layer_ended", "guard_layer_expected")
            ),
        ]


class ExternalSnapshot(models.Model):
    taken_at = models.DateTimeField(db_default=Now())
    source = models.TextField()
    kind = models.TextField()
    payload = models.JSONField()

    class Meta:
        db_table = "external_snapshots"
        # For the newest row of a source and kind, read by `/dash/` (uptime) and `/dash/evals` (LangSmith).
        indexes = [
            models.Index(fields=["source", "kind", "-taken_at", "-id"], name="external_snapshots_newest")
        ]
        constraints = [
            models.CheckConstraint(
                condition=_in("source", ("langsmith", "uptimerobot")), name="external_snapshots_source_check"
            )
        ]


class AlertState(models.Model):
    """`site_down` has no row: UptimeRobot sends it by email itself (LLD "6.10 Alerts")."""

    kind = models.TextField(primary_key=True)
    open_since = models.DateTimeField(null=True)
    last_sent_at = models.DateTimeField(null=True)
    closed_at = models.DateTimeField(null=True)

    class Meta:
        db_table = "alert_states"
        constraints = [
            models.CheckConstraint(
                condition=_in(
                    "kind",
                    (
                        "budget_exhausted",
                        "providers_down",
                        "backup_failed",
                        "restore_failed",
                        "eval_regression",
                        "eval_regression_full",
                    ),
                ),
                name="alert_states_kind_check",
            )
        ]


class GatewayState(models.Model):
    """The API's gateway state as it last wrote it (F02-T07; LLD "4. Data"): one row, rewritten in place by
    the API, read by `/dash/`. Never deleted by retention."""

    id = models.SmallIntegerField(primary_key=True, db_default=GATEWAY_STATE_ID)
    process_id = models.UUIDField()
    seq = models.BigIntegerField()
    taken_at = models.DateTimeField()
    fresh_until = models.DateTimeField()
    mode = models.TextField()
    reason = models.TextField(null=True)
    cooldowns = models.JSONField(db_default=[])
    models_sha256 = models.TextField()

    class Meta:
        db_table = "gateway_states"
        constraints = [
            models.CheckConstraint(condition=Q(id=GATEWAY_STATE_ID), name="gateway_states_single_row"),
            models.CheckConstraint(condition=_in("mode", GATEWAY_MODES), name="gateway_states_mode_check"),
            models.CheckConstraint(
                condition=Q(reason__isnull=True) | _in("reason", GATEWAY_REASONS),
                name="gateway_states_reason_check",
            ),
            models.CheckConstraint(
                condition=Q(mode="normal", reason__isnull=True)
                | (~Q(mode="normal") & Q(reason__isnull=False)),
                name="gateway_states_reason_iff_degraded",
            ),
        ]
