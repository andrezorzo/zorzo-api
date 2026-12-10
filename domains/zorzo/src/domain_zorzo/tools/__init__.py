"""The zorzo domain's tools (LLD "6.5 Tools"), built at startup from the ports the app hands them."""

from collections.abc import Sequence

from rag_core.tools import Tool, ToolPorts

from domain_zorzo.tools.contact_options import ContactOptions
from domain_zorzo.tools.documents import VersionDocuments
from domain_zorzo.tools.get_document import GetDocument
from domain_zorzo.tools.list_projects import ListProjects
from domain_zorzo.tools.search_corpus import SearchCorpus


def build_tools(ports: ToolPorts) -> Sequence[Tool]:
    documents = VersionDocuments(ports.store)  # one read per version for the three tools that list them
    return [
        GetDocument(ports, documents),
        ListProjects(ports, documents),
        SearchCorpus(ports, documents),
        ContactOptions(ports),
    ]
