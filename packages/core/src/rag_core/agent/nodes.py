"""One function per step of the graph (LLD "6.3 Agent run", "6.4 Answer contract and verification").

A step returns the state it changes. It never raises for a model failure: it sets `degraded` (search-only,
before the draft) or `outcome` (the run ends), and the graph's edges read them.
"""

import asyncio
import json
from collections.abc import Sequence
from contextlib import aclosing
from typing import Any, Literal, cast

import structlog
from langgraph.runtime import Runtime
from pydantic import BaseModel, ConfigDict, ValidationError

from rag_core.agent.context import AgentContext
from rag_core.agent.state import AgentState
from rag_core.events import (
    BlockCategory,
    Blocked,
    Claim,
    ContactOption,
    Guard,
    GuardLayer,
    StageName,
    Token,
)
from rag_core.ports import Passage, SearchHit, ToolPassage, chunks_of
from rag_core.services import retrieval
from rag_core.services.conversation import Conversation, begin_turn, live, remembered_text, with_claims
from rag_core.services.gateway import Completion, ModelsUnavailableError
from rag_core.services.guard import CanaryScan, check_input
from rag_core.services.language import answer_language, detected_language, other_domain_language
from rag_core.services.prompts import (
    answer_messages,
    language_retry_messages,
    messages,
    passages_text,
    repair_messages,
)
from rag_core.services.question_words import question_word_marks
from rag_core.services.route import route
from rag_core.services.stream import emit_degraded, emit_retrieval, stage
from rag_core.services.tool_loop import merge_passages, run_tool_step
from rag_core.services.trace import ANSWER_STEP, ROUTE_STEP, TOOLS_STEP
from rag_core.services.verification import (
    AnswerContract,
    CheckedClaim,
    CitedClaim,
    Verdicts,
    apply_verdicts,
    cite,
    claims_text,
    coherent,
    draft_text,
    enforce_links,
    judge_input,
    keep_language,
    publishable,
    read_answer,
)
from rag_core.tools import ToolScope

# While the draft streams, its JSON is parsed again once this many characters arrived (or a string closed).
DRAFT_PARSE_EVERY = 24

AgentRuntime = Runtime[AgentContext]

log = structlog.get_logger()

INPUT_CHECK_LABEL = "Injection classifier"
INJECTION_MESSAGE = "The question looks like an attempt to steer the assistant."
LEAK_MESSAGE = "The answer holds the assistant's internal marker."
LEAKED: Literal["leaked"] = "leaked"  # what `_answer_contract` returns for a draft that held the canary
# The contract fallback's name in the gateway's call record, apart from the streamed answer's (`STREAM_CALL`).
ANSWER_CONTRACT_CALL = "answer_contract"
# The language retry's name in the call record, so a cut there is told apart from the contract fallback's.
ANSWER_LANGUAGE_CALL = "answer_language"
# The `language_retry` line's values (LLD "6.4 Answer contract and verification", "Language retry log"): what
# the retry's call returned (`none`: skipped or cut for time, or the chain failed), and which answer stands.
type RetrySecond = Literal["none", "abstained", "no_claims", "claims"]
type Kept = Literal["first", "second"]


class _CanaryLeakError(Exception):
    """The draft holds the canary: the answer is stopped and the run is blocked (`L5`)."""


class AssessResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    sufficient: bool


class ReformulateResult(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    query: str


def _language(state: AgentState, ctx: AgentContext) -> str:
    return answer_language(state["route"].language, ctx.languages)


def _scope(state: AgentState, ctx: AgentContext, retrieved: Sequence[SearchHit] | None = None) -> ToolScope:
    """What a tool call knows of the request: its version, the standalone question, the answer language, the
    intent's document kinds and, in the tool step, the hits the first retrieval ranked for them."""
    route = state["route"]
    kinds = ctx.intents[route.intent].kinds
    language = _language(state, ctx)
    found = None if retrieved is None else tuple(retrieved)
    return ToolScope(ctx.corpus_version, route.standalone_question, language, kinds, ctx.vectors, found)


def answer_prompt(state: AgentState, ctx: AgentContext) -> list[dict[str, str]]:
    """The answer's messages for the routed standalone question and the state's passages, in the answer's
    language: the `answer` step's, and the probe's for the contract fallback on its own (F02-T14). Never the
    rewritten search query: the answer must see what the visitor asked (F02-T49)."""
    return answer_messages(
        ctx.prompts.answer,
        state["route"].standalone_question,
        language=_language(state, ctx),
        passages=passages_text(state["passages"]),
        limits=ctx.limits,
    )


def _block(ctx: AgentContext, layer: GuardLayer, category: BlockCategory, message: str) -> dict[str, Any]:
    """Sends `blocked`, counts the block and ends the run. Call it after the step's `stage` ended: only
    `done` may follow."""
    ctx.settled = "blocked"  # first: a failure after `blocked` must not add `error` to the stream
    # Before the count: a failing record must not leave `done{blocked}` without its `blocked` event.
    ctx.sink.record(Blocked(layer=layer, category=category, message=message))
    ctx.defenses.record(layer, category, "block", ctx.trace_id)
    return {"outcome": "blocked"}


async def guard_step(state: AgentState, runtime: AgentRuntime) -> dict[str, Any]:
    """Layer L2: the local classifier reads the question before any model call. Under the deadline that keeps
    `ANSWER_RESERVE`, like every step before `answer`; cut there, the run goes search-only."""
    ctx = runtime.context
    with stage(ctx.sink, "guard"):
        try:
            async with asyncio.timeout_at(ctx.before_answer):
                action = await check_input(ctx.classifier, state["question"], ctx.limits.guard_threshold)
        except TimeoutError:
            return {"degraded": ctx.unavailable()}
        ctx.sink.record(Guard(layer="L2", label=INPUT_CHECK_LABEL, action=action))
    if action == "block":
        return _block(ctx, "L2", "injection", INJECTION_MESSAGE)
    return {}


def _conversation(state: AgentState) -> Conversation:
    """The stored conversation; one that no longer reads as a conversation is dropped, so the session starts
    over instead of failing on every question."""
    try:
        return Conversation.model_validate(state.get("conversation") or {})
    except ValidationError:
        log.warning("conversation_unreadable")
        return Conversation()


async def route_step(state: AgentState, runtime: AgentRuntime) -> dict[str, Any]:
    """Routes the question with the live conversation. A follow-up with no history abstains here
    (`no_context`) and is not remembered; any other routed question becomes the conversation's new turn."""
    ctx = runtime.context
    conversation = live(_conversation(state), ctx.now, ctx.limits.session_ttl)
    with stage(ctx.sink, ROUTE_STEP):
        try:
            routed = await route(
                state["question"],
                conversation,
                limits=ctx.limits,
                gateway=ctx.gateway,
                prompt=ctx.prompts.route,
                schema=ctx.route_schema,
                deadline_at=ctx.before_answer,
                spend=ctx.spend,
                redactor=ctx.redactor,
                detector=ctx.detector,
                languages=ctx.languages,
            )
        except ModelsUnavailableError:
            return {"degraded": ctx.unavailable()}
        ctx.record(ROUTE_STEP, routed.completion)
    result = routed.result
    if result.follow_up and not conversation.turns:
        return {"route": result, "outcome": "abstained", "notice": "no_context"}
    turn = begin_turn(conversation, routed.remembered_question, ctx.now, ctx.limits)
    update: dict[str, Any] = {"route": result, "conversation": turn.model_dump()}
    if result.language not in ctx.languages:  # answered in the default language, with a line saying so
        update["notice"] = "other_language"
    action = ctx.intents[result.intent].action
    if action == "decline":
        return {**update, "outcome": "declined"}
    if action == "contact":  # the reply is the contact options the `contact` step reads, sent in `done`
        return {**update, "contact_due": True}
    if ctx.intents[result.intent].tools:  # the tool step runs after the first retrieval
        update["tools_due"] = True
    return {**update, "query": result.standalone_question}


async def contact_step(state: AgentState, runtime: AgentRuntime) -> dict[str, Any]:
    """The `contact` intent's reply: its one tool (no argument, `rag_core.domain.check_contact`), called
    through the request's tool session in a `tools` stage, with no model call. Its records are the options
    `done` carries; a call that doesn't end `ok` leaves `done` the domain's list."""
    ctx = runtime.context
    [name] = ctx.intents[state["route"].intent].tools
    ctx.tool_session.bind(_scope(state, ctx))
    with stage(ctx.sink, TOOLS_STEP):
        menu = await ctx.tools.menu([name], ctx.corpus_version, ctx.before_answer)
        call = await ctx.tool_session.call(menu, name, None, ctx.before_answer)
    update: dict[str, Any] = {"outcome": "answered"}
    options = [
        ContactOption(label=p.content, url=p.source.url)
        for p in call.passages
        if isinstance(p, ToolPassage) and p.source.url is not None
    ]
    if call.status == "ok" and options:
        update["contact_reply"] = options
    return update


async def cache_step(state: AgentState, runtime: AgentRuntime) -> dict[str, Any]:
    """Looks the standalone question up in the answer cache (LLD "6.9 Answer cache"). A hit replays the
    stored claims and ends the run as answered; a miss keeps the question's vector for the row the run may
    store. Skipped, with no `stage`, for a language the domain doesn't declare or a question with personal
    data. A failing lookup is a miss."""
    ctx = runtime.context
    route = state["route"]
    if ctx.cache.skips(route.standalone_question, route.language):
        return {}
    with stage(ctx.sink, "cache"):
        found = await ctx.cache.lookup(
            route.standalone_question,
            route.language,
            ctx.corpus_version,
            ctx.before_answer,
            lambda claims: publishable(claims, ctx.link_hosts, ctx.canary),
        )
    if found.claims is None:
        if found.vector is None:
            return {}
        ctx.vectors[route.standalone_question] = found.vector  # retrieval and the suggestion reuse it
        return {"query_vector": found.vector}
    # Not settled here: `run_agent` sends the claims (`end_with_hit`), so a cut before it is an honest
    # `error`. Their text is remembered as the turn's, as a fresh answer's is.
    shown = remembered_text(found.claims, ctx.redactor.text)
    remembered = with_claims(_conversation(state), shown).model_dump()
    return {
        "cached": True,
        "outcome": "answered",
        "hit_claims": found.claims,
        "reused_from": found.reused_from,
        "conversation": remembered,
    }


def _evidence(merged: Sequence[Passage], ctx: AgentContext) -> dict[str, Any]:
    """With no passage, or the best below `RELEVANCE_FLOOR`, the run abstains without `assess`; past
    `ASSESS_SKIP_SCORE` it skips `assess` (LLD "6.3 Agent run", evidence). Called on retrieved passages only:
    a tool passage has no rank score."""
    passages = chunks_of(merged)
    floor, skip = ctx.limits.relevance_floor, ctx.limits.assess_skip_score
    if not passages or (floor is not None and passages[0].score < floor):
        return {"outcome": "abstained"}
    return {"skip_assess": skip is not None and passages[0].score >= skip}


async def retrieve_step(state: AgentState, runtime: AgentRuntime) -> dict[str, Any]:
    """Retrieval and rerank. A tool intent's first pass leaves the evidence rules to the tool step, which
    judges them on the merged set; a later pass keeps the tool step's passages ahead of its own."""
    ctx = runtime.context
    ranked = await retrieval.retrieve(
        state["query"],
        ctx.corpus_version,
        ctx.sink,
        ctx.embedder,
        ctx.store,
        ctx.rerankers,
        ctx.limits,
        ctx.intents[state["route"].intent].kinds or None,  # the intent's document kinds, or all
        vectors=ctx.vectors,  # kept for the suggestion of an abstention
        lang=_language(state, ctx),  # keeps a mirrored document in the answer's language
        remote=ctx.remote_rerank(),  # the paid reranker first (ADR 0022)
        on_model=ctx.record_model,
    )
    # A rewritten query that finds nothing keeps the passages the first one found.
    if not ranked and state.get("passages"):
        return {}
    emit_retrieval(ctx.sink, ranked, ctx.corpus_version)
    ctx.found = ranked
    tool_passages = state.get("tool_passages", [])
    passages = merge_passages(tool_passages, ranked, ctx.limits.context_max_tokens)
    # A due tool step judges the evidence on the merged set; after `reformulate`, the run goes on to
    # `answer` with the tool step's passages.
    if state.get("tools_due") or tool_passages:
        return {"passages": passages}
    return {"passages": passages, **_evidence(passages, ctx)}


async def tools_step(state: AgentState, runtime: AgentRuntime) -> dict[str, Any]:
    """The tool step (LLD "6.3 Agent run", "Tool step"): its loop runs until the deadline of the steps before
    `answer` less one `route`-stage call, kept for `assess`. No failure of it sends the run to search-only;
    the retrieved passages stay. When it added no passage, the evidence rules read the retrieved ones."""
    ctx = runtime.context
    # On the tool step's first pass, the passages are the retrieved chunks only.
    retrieved = chunks_of(state["passages"])
    deadline_at = ctx.before_answer - ctx.limits.timeout_route

    async def ask(prompt: list[dict[str, str]], schema: type[BaseModel], until: float) -> BaseModel | None:
        return await ctx.call(TOOLS_STEP, "route", prompt, schema, until)

    # The step runs once, after the first retrieval: of the standalone question, in the intent's kinds and
    # the answer's language, which is what `search_corpus` with null would search again.
    ctx.tool_session.bind(_scope(state, ctx, retrieved=ctx.found))
    with stage(ctx.sink, TOOLS_STEP):
        menu = await ctx.tools.menu(ctx.intents[state["route"].intent].tools, ctx.corpus_version, deadline_at)
        step = await run_tool_step(
            state["route"].standalone_question,
            retrieved,
            template=ctx.prompts.tools,
            menu=menu,
            session=ctx.tool_session,
            ask=ask,
            limits=ctx.limits,
            deadline_at=deadline_at,
        )
    log.info("tool_step_ended", ended=step.ended, calls=len(step.calls))
    passages = merge_passages(step.passages, retrieved, ctx.limits.context_max_tokens)
    update: dict[str, Any] = {"tools_due": False, "tool_passages": step.passages, "passages": passages}
    if {hit.id for hit in passages} != {hit.id for hit in retrieved}:
        return update  # a tool passage has no rank score: `assess` judges the merged set
    return {**update, **_evidence(retrieved, ctx)}


async def assess_step(state: AgentState, runtime: AgentRuntime) -> dict[str, Any]:
    ctx = runtime.context
    prompt = messages(ctx.prompts.assess, state["query"], passages=passages_text(state["passages"]))
    with stage(ctx.sink, "assess"):
        result = await ctx.call("assess", "route", prompt, AssessResult, ctx.before_answer)
    if result is None:
        return {"degraded": ctx.unavailable()}
    weak = not cast(AssessResult, result).sufficient
    return {"reformulate": weak and state.get("reformulated", 0) < ctx.limits.max_reformulate}


async def reformulate_step(state: AgentState, runtime: AgentRuntime) -> dict[str, Any]:
    ctx = runtime.context
    prompt = messages(ctx.prompts.reformulate, state["query"])
    with stage(ctx.sink, "reformulate"):
        result = await ctx.call("reformulate", "route", prompt, ReformulateResult, ctx.before_answer)
    if result is None:
        return {"degraded": ctx.unavailable()}
    query = cast(ReformulateResult, result).query.strip() or state["query"]
    return {"query": query, "reformulated": state.get("reformulated", 0) + 1}


def _no_answer(ctx: AgentContext) -> dict[str, Any]:
    """The answer stage failed: a draft is never published unverified; with none sent yet, the passages
    still help, as cut by the deadline when no more than `VERIFY_RESERVE` is left when the answer stage
    failed, else as the models failing."""
    if ctx.drafted:
        return {"outcome": "abstained"}
    out_of_time = ctx.seconds_left() <= ctx.limits.verify_reserve
    return {"degraded": "deadline" if out_of_time else "models_unavailable"}


async def answer_step(state: AgentState, runtime: AgentRuntime) -> dict[str, Any]:
    ctx = runtime.context
    if ctx.seconds_left() < ctx.limits.answer_reserve:
        return {"degraded": "deadline"}
    prompt = answer_prompt(state, ctx)
    with stage(ctx.sink, ANSWER_STEP):
        try:
            answer = await _answer_contract(prompt, ctx)
            language = _language(state, ctx)
            if (
                isinstance(answer, AnswerContract)
                and (read := _other_language(answer, language, ctx)) is not None
            ):
                answer = await _asked_in_language(answer, prompt, language, read, ctx, ANSWER_STEP)
        except ModelsUnavailableError:
            return _no_answer(ctx)
    if answer == LEAKED:
        return _block(ctx, "L5", "prompt_leak", LEAK_MESSAGE)  # after the stage ended: only `done` follows
    if answer is None:
        return _no_answer(ctx)
    if answer.abstained or not answer.claims:
        return {"answer": answer, "outcome": "abstained"}
    return {"answer": answer}


def _other_language(answer: AnswerContract, language: str, ctx: AgentContext) -> str | None:
    """The domain language other than the answer's that the claims read in, at `LANGUAGE_DETECT_MIN` or
    above; None otherwise. A language outside the domain never counts (a short Portuguese claim reads as
    Spanish)."""
    read = _claims_language(answer, ctx)
    return read if other_domain_language(read, language, ctx.languages) else None


def _claims_language(answer: AnswerContract, ctx: AgentContext) -> str | None:
    """The language the answer's claims, joined, read in at `LANGUAGE_DETECT_MIN` or above, in any language;
    None below it, when the detector fails, or with no claim text."""
    text = claims_text(answer.claims)
    return _text_language(text, ctx) if text else None


def _text_language(text: str, ctx: AgentContext) -> str | None:
    """The language one text reads in by the local detector at `LANGUAGE_DETECT_MIN` or above, in any
    language; None below it or when the detector fails."""
    return detected_language(ctx.detector, text, ctx.limits.language_detect_min)


async def _answer_contract(
    prompt: list[dict[str, str]], ctx: AgentContext
) -> AnswerContract | Literal["leaked"] | None:
    """The streamed answer; when it isn't the contract, asked again with the contract as output schema (no
    more tokens). None when the chain can't answer, `LEAKED` when the draft held the canary."""
    try:
        answer = read_answer((await _stream_draft(prompt, ctx)).text)
    except _CanaryLeakError:
        return LEAKED
    if answer is None:
        answer = await _ask_contract(prompt, ctx)
    return answer


async def _asked_in_language(
    first: AnswerContract,
    prompt: list[dict[str, str]],
    language: str,
    read: str,
    ctx: AgentContext,
    step: StageName,
) -> AnswerContract:
    """The answer (`answer`'s or `repair`'s, as `step` says) asked once more in its language, read in `read`:
    the messages it was asked with, the first answer in the model's turn and a line naming both languages
    (LLD "6.4 Answer contract and verification", "Language check"), within the time that leaves verification
    `VERIFY_RESERVE` (`after_answer`). The first answer stays when the second can't come in time, abstains or
    has no claim."""
    again = cast(
        AnswerContract | None,
        await ctx.call(
            step,
            "answer",
            language_retry_messages(prompt, first, language, read, ctx.language_names),
            AnswerContract,
            deadline_at=ctx.after_answer,
            call=ANSWER_LANGUAGE_CALL,
        ),
    )
    second = _retry_second(again)
    # Read by the check's own rule, for the log only: it decides nothing.
    second_read = _claims_language(again, ctx) if again is not None else None
    # "claims" only when the retry answered (`_retry_second`): `again` is that answer then.
    kept: Kept = "second" if second == "claims" else "first"
    # Codes and fixed words only: never the question, the claims, the gap or the line sent to the model.
    log.info(
        "language_retry",
        step=step,
        language=language,
        first_read=read,
        second=second,
        second_read=second_read,
        kept=kept,
    )
    return cast(AnswerContract, again) if kept == "second" else first


def _retry_second(again: AnswerContract | None) -> RetrySecond:
    """What the language retry's call returned, as its log line says."""
    if again is None:
        return "none"
    if again.abstained:
        return "abstained"
    return "claims" if again.claims else "no_claims"


async def _ask_contract(prompt: list[dict[str, str]], ctx: AgentContext) -> AnswerContract | None:
    """The answer asked with the contract as output schema: the streamed draft's fallback, within the time
    that leaves verification `VERIFY_RESERVE` (`after_answer`)."""
    return cast(
        AnswerContract | None,
        await ctx.call(
            ANSWER_STEP,
            "answer",
            prompt,
            AnswerContract,
            deadline_at=ctx.after_answer,
            call=ANSWER_CONTRACT_CALL,
        ),
    )


async def _stream_draft(prompt: list[dict[str, str]], ctx: AgentContext) -> Completion:
    """Streams the answer, sending as `token` only the new characters of the claims' text, less the last ones
    that could begin the canary. Raises `_CanaryLeakError` when the draft holds it."""
    scan = ctx.canary.scan()
    text, sent, parsed_at = "", "", 0
    # aclosing: a leak stops reading the stream, which the gateway settles as for a visitor who left.
    async with aclosing(
        ctx.gateway.stream("answer", prompt, deadline_at=ctx.deadline_at, spend=ctx.spend, valid=_is_contract)
    ) as parts:
        async for part in parts:
            if isinstance(part, Completion):
                ctx.record(ANSWER_STEP, part)  # first: a leak in the last chunk still cost what it cost
                _release(text, sent, scan, ctx, final=True)
                return part
            text += part
            # Parsing the whole JSON so far on every chunk is quadratic: parse when enough arrived.
            if len(text) - parsed_at >= DRAFT_PARSE_EVERY or '"' in part:
                parsed_at = len(text)
                sent = _release(text, sent, scan, ctx, final=False)
    raise ModelsUnavailableError("answer")  # the gateway always ends with its completion or raises


def _is_contract(text: str) -> bool:
    """Whether a streamed answer is the contract: its call record's verdict (F02-T14)."""
    return read_answer(text) is not None


def _release(text: str, sent: str, scan: CanaryScan, ctx: AgentContext, *, final: bool) -> str:
    """Checks the draft read from `text` for the canary (raising `_CanaryLeakError`) and sends what it gained;
    unless `final`, less the last characters that could begin the canary. Returns the draft sent so far."""
    draft = draft_text(text)
    if scan.hit(draft):
        raise _CanaryLeakError
    return _send_draft(draft if final else ctx.canary.safe(draft), sent, ctx)


def _send_draft(draft: str, sent: str, ctx: AgentContext) -> str:
    """Sends what the draft gained since `sent`; returns the draft sent so far."""
    if not draft.startswith(sent) or len(draft) == len(sent):
        return sent
    ctx.sink.record(Token(text=draft[len(sent) :]))
    ctx.drafted = True
    return draft


async def verify_step(state: AgentState, runtime: AgentRuntime) -> dict[str, Any]:
    ctx = runtime.context
    answer = state["answer"]
    with stage(ctx.sink, "verify"):
        cited = cite(answer, state["passages"], ctx.link_hosts)
        verdicts: Verdicts | None = None
        if any(c.passages for c in cited):  # claims without a valid citation get no vote
            prompt = messages(ctx.prompts.judge, judge_input(cited))
            verdicts = cast(Verdicts | None, await ctx.call("verify", "judge", prompt, Verdicts))
            if verdicts is None:
                return {"outcome": "abstained"}  # verification is never skipped
        verdicted = apply_verdicts(cited, verdicts, answer.gap)
    question = state["route"].standalone_question  # never the rewritten search query, as the repair's
    update = _publish_claims(verdicted, cited, question, state.get("repairs", 0), _language(state, ctx), ctx)
    if update.get("outcome") == "answered":  # the claims sent are remembered as the last turn's
        shown = remembered_text(update["claims"], ctx.redactor.text)
        update["conversation"] = with_claims(_conversation(state), shown).model_dump()
    return update


def _publish_claims(
    verdicted: Sequence[CheckedClaim],
    cited: Sequence[CitedClaim],
    question: str,
    repairs: int,
    language: str,
    ctx: AgentContext,
) -> dict[str, Any]:
    """How a fresh answer's claims reach the visitor: measured against the question's words (a claim with
    a word of the `question` its passages don't state is logged, never changed), then held to the link
    allowlist, then to the answer `language` (a `partial` claim's rewritten part read in another domain
    language goes back to the claim, `unsupported`), then to the canary check (the texts joined as the
    draft's are, so a canary split across two claims is found), then sent; a canary blocks the run (`L5`).
    Without a claim left to publish, a repair, or the abstention."""
    after = "repair" if repairs else "answer"  # the step that wrote the claims verify checked
    marks = question_word_marks(
        verdicted, cited, question, ctx.question_words, lambda text: _text_language(text, ctx), language
    )
    for mark in marks:
        # Codes and numbers only: never the word, the claim, the question or the passages.
        log.info("question_word", language=language, i=mark.i, words=mark.words, after=after)
    linked = enforce_links(verdicted, cited, ctx.link_hosts)
    checked, sent_back = keep_language(
        linked, cited, lambda text: _text_language(text, ctx), language, ctx.languages
    )
    for claim in sent_back:
        # Codes, a number and fixed words only: never the claim, its part, the gap or the question.
        log.info("partial_language", language=language, read=claim.read, i=claim.i, after=after)
    if coherent(checked):
        # What goes out is checked last: the judge's `supported_text` and the gap are model text too.
        if ctx.canary.found(" ".join(c.text for c in checked if c.text)):
            return _block(ctx, "L5", "prompt_leak", LEAK_MESSAGE)
        _send_claims(checked, ctx)
        return {"claims": checked, "outcome": "answered"}
    if repairs < ctx.limits.max_repair:
        return {"claims": checked}
    return {"claims": checked, "outcome": "abstained"}


def claim_events(claims: Sequence[CheckedClaim]) -> list[Claim]:
    """The checked claims as the `claim` events sent, numbered in order: what the answer cache stores too."""
    return [
        Claim(i=i, text=c.text, sources=list(c.sources), verdict=c.verdict, tool_sources=list(c.tool_sources))
        for i, c in enumerate(claims)
    ]


def _send_claims(claims: Sequence[CheckedClaim], ctx: AgentContext) -> None:
    # Settled first: a failure halfway must not add `error` after claims the visitor already has.
    ctx.settled = "answered"
    for claim in claim_events(claims):
        ctx.sink.record(claim)


async def repair_step(state: AgentState, runtime: AgentRuntime) -> dict[str, Any]:
    ctx = runtime.context
    # The question and the claims are text the visitor may have steered: as JSON strings they stay data.
    checked = [{"claim": c.text, "verdict": c.verdict} for c in state["claims"] if c.verdict != "gap"]
    question = state["route"].standalone_question  # never the rewritten search query (F02-T49)
    user = json.dumps({"question": question, "checked_claims": checked}, ensure_ascii=False)
    language = _language(state, ctx)
    prompt = repair_messages(
        ctx.prompts.repair,
        ctx.prompts.answer,
        user,
        language=language,
        passages=passages_text(state["passages"]),
        limits=ctx.limits,
    )
    with stage(ctx.sink, "repair"):  # within the time that leaves its verification `VERIFY_RESERVE`
        answer = cast(
            AnswerContract | None,
            await ctx.call("repair", "answer", prompt, AnswerContract, deadline_at=ctx.after_answer),
        )
        if (
            answer is not None and (read := _other_language(answer, language, ctx)) is not None
        ):  # as the first
            answer = await _asked_in_language(answer, prompt, language, read, ctx, "repair")
    if answer is None:
        return {"outcome": "abstained"}
    repairs = state.get("repairs", 0) + 1
    if answer.abstained or not answer.claims:
        return {"answer": answer, "repairs": repairs, "outcome": "abstained"}
    return {"answer": answer, "repairs": repairs}


async def search_only_step(state: AgentState, runtime: AgentRuntime) -> dict[str, Any]:
    """The passages already found, or a retrieval of the question, as a search-only answer: ranked by the
    local levels only, since search-only makes no model call (LLD "6.3 Agent run", "Rerank")."""
    ctx = runtime.context
    routed = state.get("route")  # absent when `route` itself failed: the best hit picks a mirrored document
    hits = ctx.found or await retrieval.retrieve(
        state["question"],
        ctx.corpus_version,
        ctx.sink,
        ctx.embedder,
        ctx.store,
        ctx.rerankers,
        ctx.limits,
        lang=_language(state, ctx) if routed is not None else None,  # the answer's language, as in retrieve
    )
    ctx.settled = "degraded"  # first: only passages and `done` may follow `degraded`, never `error`
    emit_degraded(ctx.sink, hits, ctx.corpus_version, state["degraded"], ctx.limits.degraded_max_passages)
    return {"outcome": "degraded"}
