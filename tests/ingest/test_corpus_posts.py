"""F04-T10 AC1: the corpus posts and their code references.

- Every corpus document of kind `post`, in both languages, fits `get_document`'s cap: split by the ingest's
  own chunker with the real `limits.yaml`, `fitting_count()` keeps all its chunks (LLD "6.5 Tools"), so the
  tool opens it whole. F04-T11 to F04-T13 add no size check of their own: this one covers every post.
- A code reference in a corpus document is an inline code span `<repo>/<path>:<line>`, or `<repo>/<path>` for
  a file or folder (LLD "Published data", "Corpus posts on the blog"). Each one has a row in the hand-written
  table below, as `test_corpus_values.py` does for rule values, and appears in both languages of its post. A
  zorzo-api row's line must hold its anchor text, so a change that moves a referenced line fails here until
  the post's number and the row follow, in the same PR. zorzo-site rows are checked only with
  `ZORZO_SITE_DIR` set to a zorzo-site checkout, at each post review (F04-T10 decision 3)."""

import asyncio
import functools
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

import pytest
from domain_zorzo.tools.documents import VersionDocuments
from domain_zorzo.tools.get_document import GetDocument
from rag_core.ingest.chunking import split
from rag_core.ingest.frontmatter import DocumentMeta, parse
from rag_core.limits import load_limits
from rag_core.ports import SearchHit
from rag_core.tools import ToolPorts, ToolScope

from tests.conftest import CORPUS, ROOT

LIMITS = load_limits(ROOT / "config" / "limits.yaml")
POST_KIND = "post"
API_REPO = "zorzo-api"
SITE_REPO = "zorzo-site"
SITE_DIR_VARIABLE = "ZORZO_SITE_DIR"
SITE_DIR = os.environ.get(SITE_DIR_VARIABLE)
REPOS = "|".join(re.escape(repo) for repo in (API_REPO, SITE_REPO))
# The reference form: the repo, the path from its root, and an optional line from 1. No ranges.
REF = re.compile(rf"`({REPOS})/([^`\s:]+)(?::([1-9]\d*))?`")
# Any inline code span that names a repo's path: each must be a reference in the form above.
REPO_CODE = re.compile(rf"`(?:{REPOS})/[^`]*`")
# A fenced code block, and a repo's path written in one: references are inline code spans, which a fenced
# block would hide from the sweep above.
FENCED = re.compile(r"^(```|~~~).*?^\1", re.S | re.M)
REPO_PATH = re.compile(rf"\b(?:{REPOS})/\S*")

REQUEST = "understanding-the-code-request"
BACKEND = "understanding-the-code-backend"
SITE = "understanding-the-code-site"
EVAL_SET = "evals-the-eval-set"
METRICS = "evals-layers-and-metrics"
EVAL_JUDGE = "evals-the-eval-judge"
ACTIVATION = "evals-the-activation-gate"
RUNS = "evals-pre-release-and-nightly-runs"
EVALS_PAGE = "evals-reading-the-evals-page"
ROUNDS = "evals-model-rounds"
HOW_THIS_WAS_BUILT = [
    "how-this-was-built-idea-to-spec",
    "how-this-was-built-tasks-and-plans",
    "how-this-was-built-code-to-merge",
]
DASHBOARD = "reading-the-dashboard"


@dataclass(frozen=True)
class Ref:
    """A code reference of a post: the post's base (without the language), the reference as written without
    its backticks, and the text its line must start with (None for a file or folder). The reference is
    parsed once into `repo`, `path` and `line`, and a row that isn't in the form, or has a line with no
    anchor (or an anchor with no line), fails when the module is imported."""

    post: str
    ref: str
    anchor: str | None = None
    repo: str = field(init=False)
    path: str = field(init=False)
    line: int | None = field(init=False)

    def __post_init__(self) -> None:
        match = REF.fullmatch(f"`{self.ref}`")
        assert match, f"{self.ref!r} is not in the reference form"
        repo, path, line = match.groups()
        assert (self.anchor is None) == (line is None), f"{self.ref}: a line needs an anchor, a path none"
        object.__setattr__(self, "repo", repo)
        object.__setattr__(self, "path", path)
        object.__setattr__(self, "line", int(line) if line else None)


REFS = [
    # Part 1: zorzo-api and the path of a question.
    Ref(REQUEST, "zorzo-api/pyproject.toml:22", "members = ["),
    Ref(REQUEST, "zorzo-api/pyproject.toml"),
    Ref(REQUEST, "zorzo-api/packages/core/src/rag_core/domain.py:84", "def load_domain"),
    Ref(REQUEST, "zorzo-api/apps/api/"),
    Ref(REQUEST, "zorzo-api/apps/api/src/rag_api/main.py:198", "def create_app"),
    Ref(REQUEST, "zorzo-api/apps/api/src/rag_api/ask.py:128", "async def ask"),
    Ref(REQUEST, "zorzo-api/contracts/"),
    Ref(REQUEST, "zorzo-api/packages/core/src/rag_core/events.py:267", "def sse_schema"),
    Ref(REQUEST, "zorzo-api/packages/core/src/rag_core/agent/"),
    Ref(REQUEST, "zorzo-api/packages/core/src/rag_core/agent/graph.py:97", "def build_graph"),
    Ref(REQUEST, "zorzo-api/packages/core/src/rag_core/agent/memory.py:13", "def checkpointer"),
    Ref(REQUEST, "zorzo-api/packages/core/src/rag_core/services/retrieval.py:53", "async def retrieve"),
    Ref(REQUEST, "zorzo-api/packages/core/src/rag_core/adapters/pgvector_store.py:158", "async def search"),
    Ref(REQUEST, "zorzo-api/packages/core/src/rag_core/services/gateway.py:204", "class ModelGateway"),
    Ref(REQUEST, "zorzo-api/config/models.yaml"),
    Ref(REQUEST, "zorzo-api/packages/core/src/rag_core/adapters/litellm_models.py:73", "class LiteLLMModels"),
    Ref(REQUEST, "zorzo-api/packages/core/src/rag_core/services/verification.py:134", "def cite"),
    Ref(
        REQUEST,
        "zorzo-api/packages/core/src/rag_core/services/answer_cache.py:37",
        "class AnswerCacheService",
    ),
    Ref(REQUEST, "zorzo-api/packages/core/src/rag_core/services/gate.py:35", "class Gate"),
    Ref(REQUEST, "zorzo-api/packages/core/src/rag_core/services/guard.py:73", "async def check_input"),
    Ref(REQUEST, "zorzo-api/packages/core/src/rag_core/adapters/prompt_guard.py"),
    # Part 2: zorzo-api's tools, ingest, evals and dashboard.
    Ref(BACKEND, "zorzo-api/packages/core/src/rag_core/tools.py:171", "class ToolRegistry"),
    Ref(BACKEND, "zorzo-api/packages/core/src/rag_core/services/tool_loop.py:111", "async def run_tool_step"),
    Ref(BACKEND, "zorzo-api/domains/zorzo/src/domain_zorzo/tools/"),
    Ref(BACKEND, "zorzo-api/packages/core/src/rag_core/ingest/"),
    Ref(BACKEND, "zorzo-api/packages/core/src/rag_core/ingest/pipeline.py:56", "async def run_ingest"),
    Ref(BACKEND, "zorzo-api/packages/core/src/rag_core/ingest/pipeline.py:169", "def activation_refusal"),
    Ref(BACKEND, "zorzo-api/apps/ingest/"),
    Ref(BACKEND, "zorzo-api/packages/core/src/rag_core/evals/"),
    Ref(BACKEND, "zorzo-api/packages/core/src/rag_core/evals/runner.py:727", "async def run_eval"),
    Ref(BACKEND, "zorzo-api/apps/evals/"),
    Ref(BACKEND, "zorzo-api/apps/dashboard/"),
    Ref(BACKEND, "zorzo-api/apps/dashboard/data/models.py:47", "class CorpusVersion"),
    Ref(BACKEND, "zorzo-api/domains/zorzo/src/domain_zorzo/"),
    Ref(BACKEND, "zorzo-api/domains/zorzo/src/domain_zorzo/domain.yaml"),
    Ref(BACKEND, "zorzo-api/config/"),
    Ref(BACKEND, "zorzo-api/config/limits.yaml"),
    Ref(BACKEND, "zorzo-api/config/evals.yaml"),
    Ref(BACKEND, "zorzo-api/contracts/sse-v1.schema.json"),
    Ref(BACKEND, "zorzo-api/infra/"),
    Ref(BACKEND, "zorzo-api/docs/"),
    Ref(BACKEND, "zorzo-api/tests/"),
    Ref(BACKEND, "zorzo-api/tests/fakes/"),
    Ref(BACKEND, "zorzo-api/tests/fakes/openrouter.py:75", "class FakeOpenRouter"),
    # Part 3: zorzo-site, the front.
    Ref(SITE, "zorzo-site/astro.config.mjs"),
    Ref(SITE, "zorzo-site/src/pages/"),
    Ref(SITE, "zorzo-site/src/components/"),
    Ref(SITE, "zorzo-site/src/i18n/"),
    Ref(SITE, "zorzo-site/src/layouts/Base.astro"),
    Ref(SITE, "zorzo-site/src/lib/zorzo-api.mjs"),
    Ref(SITE, "zorzo-site/public/assets/fonts/"),
    Ref(SITE, "zorzo-site/src/content/rounds/"),
    Ref(SITE, "zorzo-site/src/content.config.ts:338", "const corpusPosts"),
    Ref(SITE, "zorzo-site/src/markdown/"),
    Ref(SITE, "zorzo-site/src/lib/blog.mjs"),
    Ref(SITE, "zorzo-site/src/scripts/main.js"),
    Ref(SITE, "zorzo-site/src/scripts/data/published.js:35", "export function loadPublished"),
    Ref(SITE, "zorzo-site/src/scripts/data/api.js"),
    Ref(SITE, "zorzo-site/src/scripts/data/api.js:83", "async function* read"),
    Ref(SITE, "zorzo-site/src/scripts/scene/"),
    Ref(SITE, "zorzo-site/src/scripts/scene/layout.js:7", "export const REGION"),
    Ref(SITE, "zorzo-site/src/scripts/scene/layout.js:30", "export function placeChunks"),
    Ref(SITE, "zorzo-site/public/assets/data/brain.json"),
    Ref(SITE, "zorzo-site/public/assets/data/entities.json"),
    Ref(SITE, "zorzo-site/src/scripts/ui/"),
    Ref(SITE, "zorzo-site/src/scripts/ui/ask.js:23", "export function startAsk"),
    Ref(SITE, "zorzo-site/src/scripts/i18n.js"),
    Ref(SITE, "zorzo-site/public/_routes.json"),
    Ref(SITE, "zorzo-site/functions/"),
    Ref(SITE, "zorzo-site/edge/"),
    Ref(SITE, "zorzo-site/edge/unwired.js:7", "export function unwired"),
    Ref(SITE, "zorzo-site/wrangler.toml"),
    Ref(SITE, "zorzo-site/tools/"),
    Ref(SITE, "zorzo-site/tests/"),
    # "How the site is evaluated" (F04-T13).
    Ref(EVAL_SET, "zorzo-api/domains/zorzo/src/domain_zorzo/evals/"),
    Ref(METRICS, "zorzo-api/config/evals.yaml"),
    Ref(METRICS, "zorzo-api/packages/core/src/rag_core/evals/metrics.py"),
    Ref(EVAL_JUDGE, "zorzo-api/domains/zorzo/src/domain_zorzo/evals/prompts/"),
    Ref(EVAL_JUDGE, "zorzo-api/domains/zorzo/src/domain_zorzo/evals/judge_sample.yaml"),
    Ref(ACTIVATION, "zorzo-api/domains/zorzo/src/domain_zorzo/corpus/"),
    Ref(ACTIVATION, "zorzo-api/packages/core/src/rag_core/ingest/pipeline.py:169", "def activation_refusal"),
    Ref(RUNS, "zorzo-api/domains/zorzo/src/domain_zorzo/evals/nightly.yaml"),
    Ref(EVALS_PAGE, "zorzo-api/apps/dashboard/pages/eval_catalog.py"),
    Ref(ROUNDS, "zorzo-site/src/content/rounds/"),
    # "How this was built": each part names the rules' current source.
    *[Ref(slug, "zorzo-api/AGENTS.md") for slug in HOW_THIS_WAS_BUILT],
    # F04-T12, "Reading the dashboard", part 1.
    Ref(DASHBOARD, "zorzo-api/apps/dashboard/"),
]


DOCUMENTS = [(path, *parse(path.read_text())) for path in sorted(CORPUS.glob("*.md"))]
POSTS = [(path, meta, body) for path, meta, body in DOCUMENTS if meta.kind == POST_KIND]
# The checkouts the references are read in: zorzo-site's only when its path is given.
CHECKOUTS = {API_REPO: ROOT, **({SITE_REPO: Path(SITE_DIR)} if SITE_DIR else {})}


@functools.cache
def _lines(path: Path) -> list[str]:
    return path.read_text().splitlines()


def _check(row: Ref, checkout: Path) -> None:
    """The row's file or folder exists in the checkout, and its line, if any, starts with the anchor."""
    assert ".." not in Path(row.path).parts, f"{row.ref} leaves its repository"
    assert not Path(row.path).is_absolute(), f"{row.ref} is not relative to its repository"
    want_dir = row.path.endswith("/")
    target = checkout / row.path
    if row.line is None:
        exists = target.is_dir() if want_dir else target.is_file()
        assert exists, f"{row.post}: {row.ref} names no {'folder' if want_dir else 'file'}"
        return
    assert target.is_file(), f"{row.post}: {row.ref} names no file"
    lines = _lines(target)
    assert row.line <= len(lines), f"{row.post}: {row.ref} is past the end of the file ({len(lines)} lines)"
    assert row.anchor and lines[row.line - 1].strip().startswith(row.anchor), (
        f"{row.post}: line {row.line} of {row.path} doesn't start with {row.anchor!r}; it reads "
        f"{lines[row.line - 1].strip()!r}. Update the line in both languages of the post and in this table."
    )


class ChunkStore:
    """A store whose version holds the one document it is given, as the ingest's own chunker splits it."""

    def __init__(self, meta: DocumentMeta, chunks: list[str]) -> None:
        self.meta = meta
        self.hits = [
            SearchHit(n, meta.title, text, 0.0, authority=meta.authority) for n, text in enumerate(chunks)
        ]

    async def document_chunks(self, version: int, doc_key: str) -> list[SearchHit]:
        return self.hits if doc_key == self.meta.doc_key else []


@pytest.mark.parametrize(("path", "meta", "body"), POSTS, ids=[path.name for path, _, _ in POSTS])
def test_every_corpus_post_opens_whole_within_get_document_cap(
    path: Path, meta: DocumentMeta, body: str
) -> None:
    chunks = [c.content for c in split(meta, body, LIMITS.chunk_tokens, LIMITS.chunk_overlap)]
    store = ChunkStore(meta, chunks)
    ports = ToolPorts(
        store=store,  # type: ignore[arg-type]
        limits=LIMITS,
        search=None,  # type: ignore[arg-type]
        document_kinds=(),
        contact=(),
    )
    scope = ToolScope(corpus_version=1, question="", language=meta.lang)
    documents = VersionDocuments(store)  # type: ignore[arg-type]
    opened = asyncio.run(GetDocument(ports, documents).run(meta.doc_key, scope))
    assert len(opened.passages) == len(chunks), (
        f"{path.name}: get_document keeps {len(opened.passages)} of its {len(chunks)} chunks within "
        f"CONTEXT_MAX_TOKENS ({LIMITS.context_max_tokens}); shorten it or split it into a series"
    )


def test_every_code_reference_in_the_corpus_is_in_the_reference_table_and_in_both_languages() -> None:
    assert POSTS, "the corpus has no post"
    table = {(row.post, row.ref) for row in REFS}
    assert len(table) == len(REFS), "the reference table has a repeated row"

    found: dict[str, set[tuple[str, str]]] = {}
    for path, meta, body in DOCUMENTS:
        malformed = [code for code in REPO_CODE.findall(body) if not REF.fullmatch(code)]
        assert malformed == [], f"{path.name}: not in the form `<repo>/<path>[:<line>]`: {malformed}"
        fenced = [mention for block in FENCED.finditer(body) for mention in REPO_PATH.findall(block.group())]
        assert fenced == [], f"{path.name}: a repo path in a fenced block is never checked: {fenced}"
        post = meta.doc_key.removesuffix(f"-{meta.lang}")
        refs = {(post, match.group(0).strip("`")) for match in REF.finditer(body)}
        found.setdefault(meta.lang, set()).update(refs)

    for lang, refs in sorted(found.items()):
        assert sorted(refs - table) == [], f"references in the {lang} corpus with no row in REFS"
        assert sorted(table - refs) == [], f"rows of REFS the {lang} corpus doesn't hold"


@pytest.mark.parametrize("row", [row for row in REFS if row.repo in CHECKOUTS], ids=lambda row: row.ref)
def test_every_reference_points_at_its_anchor_line(row: Ref) -> None:
    _check(row, CHECKOUTS[row.repo])


def test_the_zorzo_site_references_are_checked_with_its_checkout_given() -> None:
    if not SITE_DIR:
        pytest.skip(f"{SITE_DIR_VARIABLE} is not set: zorzo-site references are checked at each post review")
