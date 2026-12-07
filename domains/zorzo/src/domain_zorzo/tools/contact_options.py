"""`contact_options` (LLD "6.5 Tools"): how to reach him, the domain's contact list in its order."""

from rag_core.tools import Choice, ToolPorts, ToolRecord, ToolResult, ToolScope

# Seconds per attempt (LLD "9. Values and configuration"): the tool reads memory only, but every tool has a
# timeout.
CONTACT_OPTIONS_TIMEOUT_S = 0.5


class ContactOptions:
    """No argument. Result: one record per contact option of `domain.yaml`, in order: its label as the text,
    its link as the url."""

    name = "contact_options"
    description = "Returns how to reach or hire him: each contact option with its link."
    argument = None
    argument_optional = False
    timeout = CONTACT_OPTIONS_TIMEOUT_S

    def __init__(self, ports: ToolPorts) -> None:
        self._ports = ports

    async def choices(self, corpus_version: int) -> list[Choice]:
        return []

    async def run(self, argument: str | None, scope: ToolScope) -> ToolResult:
        return ToolResult(records=[ToolRecord(option.label, option.url) for option in self._ports.contact])
