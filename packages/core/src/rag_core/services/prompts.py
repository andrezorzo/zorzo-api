"""Filling the domain's prompt templates (LLD "6.3 Agent run", context window): the messages of a call and
the passages it cites by number."""

import html
import json
import re
from collections.abc import Mapping, Sequence
from string import Template

from rag_core.limits import Limits
from rag_core.ports import Passage
from rag_core.services.gateway import estimate_tokens
from rag_core.services.verification import AnswerContract

# An opening or closing `passage` tag in a passage's text, spaces and case allowed: the `<` of each gets a
# space, so the text can't close its own tag or open another one (LLD "6.4 Answer contract and verification").
_PASSAGE_TAG = re.compile(r"<(?=\s*/?\s*passage)", re.IGNORECASE)
# The language retry's line: the language the claims were read in and the answer language, each by its name in
# the domain's `language_names` and its code, and what to rewrite in it (LLD "6.4 Answer contract and
# verification", "Language check").
LANGUAGE_RETRY = (
    "Your answer was in {read_name} (`{read}`), not in {name} (`{language}`). Write it again with the same "
    "JSON, {rewrite} only in {name}, whatever language the passages use."
)
# The gap is named only when the first answer has one: asked for a gap it lacks, a model may invent one.
RETRY_CLAIMS = "every claim"
RETRY_CLAIMS_AND_GAP = "every claim and the gap"


def _system(template: str, slots: Mapping[str, str]) -> str:
    """The filled template. Only its own `$slot`s are replaced; the values are never read as a template."""
    return Template(template).safe_substitute(slots)


def messages(template: str, question: str, /, **slots: str) -> list[dict[str, str]]:
    """The filled template as the system message and the question as the user's."""
    return [{"role": "system", "content": _system(template, slots)}, {"role": "user", "content": question}]


def _answer_slots(*, language: str, passages: str, limits: Limits) -> dict[str, str]:
    """The answer prompt's four slots: the language, the passages and the length targets."""
    return {
        "language": language,
        "passages": passages,
        "words_default": str(limits.answer_words_default),
        "words_max": str(limits.answer_words_max),
    }


def answer_messages(
    template: str, question: str, /, *, language: str, passages: str, limits: Limits
) -> list[dict[str, str]]:
    """The `answer` call's messages."""
    return messages(template, question, **_answer_slots(language=language, passages=passages, limits=limits))


def repair_messages(
    template: str, answer_template: str, user: str, /, *, language: str, passages: str, limits: Limits
) -> list[dict[str, str]]:
    """The `repair` call's messages: its template embeds the filled answer prompt (`$answer_prompt`)."""
    slots = _answer_slots(language=language, passages=passages, limits=limits)
    return messages(template, user, answer_prompt=_system(answer_template, slots))


def language_retry_messages(
    answer: Sequence[dict[str, str]],
    first: AnswerContract,
    language: str,
    read: str,
    names: Mapping[str, str],
) -> list[dict[str, str]]:
    """The answer asked again when its claims read in another of the domain's languages (LLD "6.4 Answer
    contract and verification", "Language check"): the answer's messages, the first answer's contract as JSON
    in the model's turn, then a user line naming the language `read` and the answer `language`, each by its
    name in `names` and its code, and asking for the claims, and the gap when the first answer has one (a
    blank gap is never sent, so it counts as none), in the answer language."""
    rewrite = RETRY_CLAIMS_AND_GAP if first.gap and first.gap.strip() else RETRY_CLAIMS
    line = LANGUAGE_RETRY.format(
        read_name=names[read], read=read, name=names[language], language=language, rewrite=rewrite
    )
    return [
        *answer,
        {"role": "assistant", "content": first.model_dump_json()},
        {"role": "user", "content": line},
    ]


def passages_text(passages: Sequence[Passage]) -> str:
    """The passages, numbered from 1 and marked as data, each with its source's authority. The title is
    escaped; in the text only the tags of `passage` are broken, so code the answer may quote stays as is."""
    return "\n".join(
        f'<passage n="{n}" title="{html.escape(hit.title, quote=True)}" authority="{hit.authority}">\n'
        f"{_PASSAGE_TAG.sub('< ', hit.content)}\n</passage>"
        for n, hit in enumerate(passages, 1)
    )


def fitting_count(texts: Sequence[str], max_tokens: int) -> int:
    """How many of the texts, whole and in order, fit the prompt's budget."""
    used = 0
    for n, text in enumerate(texts):
        used += estimate_tokens(len(text))
        if used > max_tokens:
            return n
    return len(texts)


def fit_passages[P: Passage](hits: Sequence[P], max_tokens: int) -> list[P]:
    """Whole passages in rank order while they fit the prompt's budget; the lowest-ranked go first."""
    return list(hits[: fitting_count([hit.content for hit in hits], max_tokens)])


def tool_messages(
    template: str, question: str, calls: Sequence[Mapping[str, object]], /, *, tools: str, passages: str
) -> list[dict[str, str]]:
    """The tool step's messages: the tools and the passages so far in the system message, the question and
    the calls made so far in the user message as JSON, so neither can pose as instructions (guard layer
    `L3`)."""
    user = json.dumps({"question": question, "calls": list(calls)}, ensure_ascii=False)
    return messages(template, user, tools=tools, passages=passages)
