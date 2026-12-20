"""Ingest gate: every document is reviewed, has valid front matter, no secret and no personal data.

The whole source is checked before anything is embedded or written; a problem names the file and the rule,
never the match (LLD "6.1 Corpus version").
"""

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path

from rag_core.domain import DomainConfig
from rag_core.ingest.frontmatter import DocumentMeta, FrontMatterError, parse
from rag_core.pii import personal_data
from rag_core.ports import Finding, SecretScanner

__all__ = ["Document", "check", "personal_data"]  # the detectors live in `rag_core.pii`

# A Markdown image (inline or by reference, both open with `![`) or an HTML `<img` tag, in any case. It fails
# closed: an escaped `\![` written as prose is reworded (LLD "6.1 Corpus version").
IMAGE = re.compile(r"!\[|<img\b", re.IGNORECASE)
IMAGE_RULE = "image in the text (the corpus stays text)"
# Anything in the source folder besides its Markdown documents, which the secret scan would read and the gate
# wouldn't (a `.gitleaksignore` would silence the scan whatever its flags).
NOT_A_DOCUMENT_RULE = "not a corpus document"


@dataclass(frozen=True)
class Document:
    meta: DocumentMeta
    body: str
    hash: str  # SHA-256 of the file, stored with the document


def _undeclared(meta: DocumentMeta, domain: DomainConfig) -> list[str]:
    """Front matter values the domain doesn't declare, named by field with the domain's own list."""
    declared = (
        ("kind", meta.kind, "kinds", domain.document_kinds),
        ("lang", meta.lang, "languages", domain.languages),
    )
    return [
        f"invalid front matter ({field}); the domain's {plural}: {', '.join(values)}"
        for field, value, plural, values in declared
        if value not in values
    ]


def _mispaired(meta: DocumentMeta, domain: DomainConfig) -> list[str]:
    """A `doc_key` ending in `-<lang>` of a declared language other than the document's would pair the wrong
    files as mirrored documents (LLD "6.3 Agent run"); named by field, never by value."""
    if any(meta.doc_key.endswith(f"-{lang}") for lang in domain.languages if lang != meta.lang):
        return ["invalid front matter (doc_key); it ends in a language other than the document's lang"]
    return []


def _images(body: str) -> list[str]:
    """The corpus stays text: a page's images live in zorzo-site, so no passage or citation carries one."""
    return [IMAGE_RULE] if IMAGE.search(body) else []


async def check(
    source: Path, scanner: SecretScanner, domain: DomainConfig
) -> tuple[list[Document], list[Finding]]:
    """Checks every document of `source`, which holds only the corpus' Markdown documents: any other entry (a
    hidden file, another extension, a subfolder, a directory named `*.md`) is a problem of its own."""
    documents: list[Document] = []
    problems: list[Finding] = []
    seen: set[str] = set()
    paths: list[Path] = []
    for path in sorted(source.iterdir()):
        if path.suffix == ".md" and (path.is_symlink() or path.is_file()):
            paths.append(path)
        else:
            problems.append(Finding(path.name, NOT_A_DOCUMENT_RULE))
    for path in paths:
        if path.is_symlink():
            # gitleaks doesn't follow links, so a linked file would be ingested without its secret scan.
            problems.append(Finding(path.name, "symlink"))
            continue
        raw = path.read_bytes()
        try:
            text = raw.decode("utf-8-sig")  # a byte order mark, as Windows editors write, is dropped
        except UnicodeDecodeError:
            problems.append(Finding(path.name, "not UTF-8"))
            continue
        try:
            meta, body = parse(text)
        except FrontMatterError as exc:
            problems.append(Finding(path.name, str(exc)))
            continue
        problems.extend(Finding(path.name, rule) for rule in _undeclared(meta, domain))
        problems.extend(Finding(path.name, rule) for rule in _mispaired(meta, domain))
        if not meta.reviewed_by_owner:
            problems.append(Finding(path.name, "not reviewed_by_owner"))
        problems.extend(Finding(path.name, rule) for rule in _images(body))
        if meta.doc_key in seen:
            problems.append(Finding(path.name, "duplicate doc_key"))
        seen.add(meta.doc_key)
        # The whole text: front matter values (the title) are published and indexed too.
        problems.extend(Finding(path.name, rule) for rule in personal_data(text, domain.pii_allowlist))
        documents.append(Document(meta, body, hashlib.sha256(raw).hexdigest()))
    problems.extend(await scanner.scan(source))
    return documents, problems
