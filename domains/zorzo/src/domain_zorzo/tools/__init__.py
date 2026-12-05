"""The zorzo domain's tools (LLD "6.5 Tools"), built at startup from the ports the app hands them."""

from collections.abc import Sequence

from rag_core.tools import Tool, ToolPorts

from domain_zorzo.tools.get_document import GetDocument


def build_tools(ports: ToolPorts) -> Sequence[Tool]:
    return [GetDocument(ports)]
