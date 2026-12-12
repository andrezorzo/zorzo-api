"""`list_projects` (LLD "6.5 Tools"): the projects of the request's corpus version, one passage each, in the
answer's language."""

from collections.abc import Sequence
from typing import get_args

from rag_core.ingest.frontmatter import ProjectStatus
from rag_core.ports import DocumentInfo, StoreUnavailableError
from rag_core.services.prompts import fitting_count
from rag_core.tools import Choice, ToolPorts, ToolRecord, ToolResult, ToolScope, ToolUnavailableError

_STATUSES: tuple[str, ...] = get_args(ProjectStatus)
_STATUSES_TEXT = f"{', '.join(_STATUSES[:-1])} or {_STATUSES[-1]}"  # "active, maintained, paused or archived"


class ListProjects:
    """No argument. Result: one record per project (a document that declares a `status`), by `doc_key`: of a
    mirrored pair, the document in the answer's language. Its text is one line (title, status, link), and
    its link is the document's `source_url`. Whole records up to `CONTEXT_MAX_TOKENS`.

    It ignores `scope.kinds`: a project is any kind's document that declares a `status`, and only
    `projects_live`, which reads every kind, declares the tool. An intent that reads only some kinds would get
    projects of every kind, so declaring the tool there needs a kinds filter first ("a tool never widens what
    an intent reads", `search_corpus`)."""

    name = "list_projects"
    description = (
        f"Lists his projects, each with its status ({_STATUSES_TEXT}) and its link. Use "
        "it for a question about his projects as a whole."
    )
    argument = None
    argument_optional = False

    def __init__(self, ports: ToolPorts) -> None:
        self._ports = ports

    @property
    def timeout(self) -> float:
        return self._ports.limits.timeout_list_projects

    async def choices(self, corpus_version: int) -> list[Choice]:
        return []

    async def run(self, argument: str | None, scope: ToolScope) -> ToolResult:
        try:
            documents = await self._ports.store.documents(scope.corpus_version)
        except StoreUnavailableError as exc:
            raise ToolUnavailableError(type(exc).__name__) from exc
        projects = _one_per_project([d for d in documents if d.status is not None], scope.language)
        records = [
            ToolRecord(f"{d.title}; status: {d.status}; link: {d.source_url}", d.source_url) for d in projects
        ]
        kept = fitting_count([r.text for r in records], self._ports.limits.context_max_tokens)
        return ToolResult(records=records[:kept])


def _project(document: DocumentInfo) -> tuple[str, str]:
    """The project a document stands for: the base of a mirrored `doc_key` (`<base>-<lang>`, `<lang>` its own
    language, LLD "6.3 Agent run", "Mirrored documents"), otherwise the document alone."""
    suffix = f"-{document.lang}"
    if document.doc_key.endswith(suffix) and len(document.doc_key) > len(suffix):
        return "base", document.doc_key.removesuffix(suffix)
    return "key", document.doc_key


def _one_per_project(documents: Sequence[DocumentInfo], language: str) -> list[DocumentInfo]:
    """One document per project, in `doc_key` order: the one in `language` when the pair has it, otherwise
    the first."""
    kept: dict[tuple[str, str], DocumentInfo] = {}
    for document in sorted(documents, key=lambda d: d.doc_key):
        project = _project(document)
        if project not in kept or (document.lang == language and kept[project].lang != language):
            kept[project] = document
    return list(kept.values())
