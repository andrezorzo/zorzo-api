"""`search_corpus` (LLD "6.5 Tools"): the retrieval pipeline again, for the standalone question, in one kind
of document or every kind the intent reads."""

from rag_core.tools import Choice, ToolPorts, ToolResult, ToolScope, ToolUnavailableError

from domain_zorzo.tools.documents import VersionDocuments

# What the tool step's prompt says each document kind holds; a kind with no label shows its own name.
KIND_LABELS = {
    "resume": "his résumé",
    "narrative": "his career narrative",
    "faq": "answers about rates, availability, visa, time zone and working hours",
    "repo": "his code repositories",
    "project_doc": "documents about his projects",
    "site_doc": "other pages about this site",
    "post": "posts about how this site, its code and its AI agent work, also on its blog",
}


class SearchCorpus:
    """Values: the domain's document kinds the version holds, each labeled; null searches every kind the
    intent reads, or returns the hits the request's retrieval already ranked for that search
    (`scope.retrieved`) without searching again. Result: the reranked chunks of the search (`RERANK_TOP_N` at
    most). A kind the intent doesn't read returns nothing, without searching: a tool never widens what an
    intent reads."""

    name = "search_corpus"
    description = (
        "Searches the sources again for the question, in one kind of document; with null, in every kind the "
        "question may read. Use it when the passages lack one kind of source."
    )
    argument = "kind"
    argument_optional = True

    def __init__(self, ports: ToolPorts, documents: VersionDocuments) -> None:
        self._ports = ports
        self._documents = documents

    @property
    def timeout(self) -> float:
        return self._ports.limits.timeout_search_corpus

    async def choices(self, corpus_version: int) -> list[Choice]:
        held = {document.kind for document in await self._documents(corpus_version)}
        return [
            Choice(kind, KIND_LABELS.get(kind, kind)) for kind in self._ports.document_kinds if kind in held
        ]

    async def run(self, argument: str | None, scope: ToolScope) -> ToolResult:
        if argument is None and scope.retrieved is not None:
            return ToolResult(scope.retrieved)
        if argument is not None and scope.kinds and argument not in scope.kinds:
            return ToolResult()
        kinds = [argument] if argument is not None else list(scope.kinds) or None
        try:
            hits = await self._ports.search(
                scope.question, scope.corpus_version, kinds, scope.language, scope.vectors
            )
        except Exception as exc:  # the store's or the embedder's: the embedder port names no error type
            raise ToolUnavailableError(type(exc).__name__) from exc
        return ToolResult(hits)
