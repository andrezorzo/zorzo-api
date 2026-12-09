"""YAML front matter of a corpus document."""

import datetime
from typing import Literal, Self

import yaml
from pydantic import BaseModel, ConfigDict, Field, HttpUrl, ValidationError, model_validator
from pydantic_core import InitErrorDetails, PydanticCustomError

# A project's status (LLD "6.1 Corpus version"): the core's, the same for any domain, so the database checks
# it.
ProjectStatus = Literal["active", "maintained", "paused", "archived"]


class DocumentMeta(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    doc_key: str = Field(min_length=1, pattern=r"^[a-z0-9][a-z0-9-]*$")
    title: str = Field(min_length=1)
    kind: str = Field(min_length=1)  # one of the domain's `document_kinds` (checked by the gate)
    lang: str = Field(min_length=1)  # one of the domain's `languages` (checked by the gate)
    authority: int = Field(ge=1, le=3)
    source_url: HttpUrl | None = None
    updated: datetime.date | None = None
    reviewed_by_owner: bool
    status: ProjectStatus | None = None  # declared only by a project, whatever its kind
    # A post's place in a series on the site's blog (LLD "6.1 Corpus version"): both or neither, not stored.
    series: str | None = Field(default=None, min_length=1)  # the series name, in the document's language
    part: int | None = Field(default=None, ge=1, strict=True)  # strict: YAML's `true` is not part 1

    @model_validator(mode="after")
    def _project_has_a_link(self) -> Self:
        """A project needs its link; the error names `source_url`, the field to add."""
        if self.status is not None and self.source_url is None:
            error = PydanticCustomError("project_link", "a project needs a source_url")
            detail = InitErrorDetails(type=error, loc=("source_url",), input=None)
            raise ValidationError.from_exception_data(type(self).__name__, [detail])
        return self

    @model_validator(mode="after")
    def _series_has_a_part(self) -> Self:
        """A series needs its part and a part its series; the error names the missing field."""
        if (self.series is None) != (self.part is None):
            missing = "part" if self.part is None else "series"
            error = PydanticCustomError("series_part", "a series needs its part and a part its series")
            detail = InitErrorDetails(type=error, loc=(missing,), input=None)
            raise ValidationError.from_exception_data(type(self).__name__, [detail])
        return self


class FrontMatterError(ValueError):
    pass


def parse(text: str) -> tuple[DocumentMeta, str]:
    """Split a document into its validated front matter and its Markdown body."""
    text = text.replace("\r\n", "\n")
    if not text.startswith("---\n"):
        raise FrontMatterError("missing front matter")
    head, sep, body = text[4:].partition("\n---\n")
    if not sep:
        if not text.rstrip("\n").endswith("\n---"):
            raise FrontMatterError("unterminated front matter")
        head, body = text[4:].rstrip("\n")[: -len("\n---")], ""
    try:
        raw = yaml.safe_load(head)
    except Exception:  # bad YAML, an impossible date (PyYAML builds dates), nesting too deep
        raise FrontMatterError("invalid front matter (unreadable YAML)") from None
    if not isinstance(raw, dict):
        raise FrontMatterError("invalid front matter (not a mapping)")
    try:
        meta = DocumentMeta.model_validate(raw)
    except ValidationError as exc:
        # Only the field names: a value could be what the gate is protecting.
        # An unknown key's name could itself be personal data, so it is reported as "unknown field".
        fields = (
            ", ".join(
                sorted(
                    {
                        "unknown field" if e["type"] == "extra_forbidden" else str(e["loc"][0])
                        for e in exc.errors()
                        if e["loc"]
                    }
                )
            )
            or "values"
        )
        raise FrontMatterError(f"invalid front matter ({fields})") from None
    return meta, body
