"""`get_document` (LLD "6.5 Tools"): one document of the request's corpus version, as its chunks in order."""

from rag_core.ports import StoreUnavailableError
from rag_core.services.prompts import fit_passages
from rag_core.tools import Choice, ToolPorts, ToolResult, ToolScope, ToolUnavailableError

from domain_zorzo.tools.documents import VersionDocuments


class GetDocument:
    """Values: the version's `doc_key`s, each labeled "title (kind, lang)". Result: the document's chunks in
    order, whole chunks up to `CONTEXT_MAX_TOKENS`, each with the document's title and authority."""

    name = "get_document"
    description = (
        "Opens one whole document of the sources (a résumé, a project, a page about this site) and returns "
        "its passages in order. Use it when the question is about a document as a whole."
    )
    argument = "doc_key"
    argument_optional = False

    def __init__(self, ports: ToolPorts, documents: VersionDocuments | None = None) -> None:
        self._ports = ports
        self._documents = documents or VersionDocuments(ports.store)

    @property
    def timeout(self) -> float:
        return self._ports.limits.timeout_get_document

    async def choices(self, corpus_version: int) -> list[Choice]:
        documents = await self._documents(corpus_version)
        return [Choice(d.doc_key, f"{d.title} ({d.kind}, {d.lang})") for d in documents]

    async def run(self, argument: str | None, scope: ToolScope) -> ToolResult:
        if argument is None:  # the registry validates the argument first: a bug
            raise ValueError("get_document needs a doc_key")
        try:
            chunks = await self._ports.store.document_chunks(scope.corpus_version, argument)
        except StoreUnavailableError as exc:
            raise ToolUnavailableError(type(exc).__name__) from exc
        return ToolResult(fit_passages(chunks, self._ports.limits.context_max_tokens))
