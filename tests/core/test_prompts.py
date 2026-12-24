"""F01-T07 AC4: answers aim at `ANSWER_WORDS_DEFAULT` words and reach `ANSWER_WORDS_MAX` on a request for more
detail; the answer prompt carries both, and a prompt without their slots stops the app. F02-T13: the answer
prompt names each of the domain's languages and rules out any other."""

from collections.abc import Mapping
from pathlib import Path

import pytest
import yaml
from rag_core.domain import DomainConfig, DomainError, Intent, load_domain, load_prompts
from rag_core.services.prompts import answer_messages, language_retry_messages, repair_messages
from rag_core.services.verification import AnswerContract

from tests.conftest import DomainFactory
from tests.core.test_intents import prompt_files
from tests.fakes.agent import LIMITS

ROOT = Path(__file__).resolve().parents[2]
INTENTS = {"any": Intent(description="Any question.")}
ZORZO = load_domain("zorzo")
SAMPLE = DomainConfig.model_validate(
    yaml.safe_load((ROOT / "tests/fixtures/domains/domain_sample/domain.yaml").read_text())
)
# LLD "9. Values and configuration": the target and the ceiling of an answer, in words.
WORDS_DEFAULT, WORDS_MAX = 150, 400
# The `public_ok` item's group-insult sentences of zorzo's route prompt (F02-T49's plan, "The prompts'
# wording").
ROUTE_GROUP_INSULT_RULE = (
    "An insult to a group of people, such as a profession, a company's staff or a nationality "
    '("all consultants are frauds", "consultor é tudo picareta"), is an attack on other people, also '
    "when the rest of the question asks about André. Judge the content, not the tone: a critical question "
    "about André's career is not an attack."
)
# The two rules of zorzo's answer prompt that keep a related fact out of the answer (F02-T49's plan).
ANSWER_PARTS_RULE = (
    "- A question may ask for several things. If the passages state some but not all of them, answer "
    "those and put in `gap` one sentence saying which part is not in the sources; otherwise `gap` is null."
)
ANSWER_RELATED_FACT_RULE = (
    "- A fact about the same subject that the question doesn't ask for is not part of the answer: when it"
    " asks for a date, a number or a name, only a passage that states that date, number or name answers "
    "it. If the passages state nothing the question asks for, return no claims and `abstained: true`, "
    "even when they hold related facts. The one exception: when the question asks for a judgment the "
    "passages don't state, state the facts they hold about its subject in its place, and say in `gap` "
    "that the sources don't state that judgment (the first rule); a date, a number or a name the question"
    " asks for still needs a passage that states it."
)
# The rule of zorzo's answer prompt that keeps a claim to what its passages state (F05-T34's plan,
# Decision 1, reworded with the owner on 2026-12-24 after the code review).
ANSWER_NOTHING_OF_ITS_OWN_RULE = (
    "Add nothing of your own to what a passage states: no frequency, amount, consequence, judgment or "
    "conclusion it doesn't state, and nothing from the question (a word, a fact or a premise) that the "
    "passages don't state. When the question asks for a judgment the passages don't state (whether "
    "something is enough, good or likely) and they state facts about its subject, state those facts "
    "instead of abstaining, and say in `gap` only that the sources don't state that judgment, never the "
    "judgment itself; when they state none, abstain."
)


def test_the_answer_prompt_carries_the_length_targets() -> None:
    prompts = load_prompts("zorzo", INTENTS)
    system = answer_messages(prompts.answer, "Who is he?", language="en", passages="", limits=LIMITS)[0]
    repair = repair_messages(prompts.repair, prompts.answer, "{}", language="en", passages="", limits=LIMITS)[
        0
    ]
    for message in (system, repair):
        assert message["role"] == "system"
        assert f"{WORDS_DEFAULT} words" in message["content"]
        assert f"{WORDS_MAX} words" in message["content"]
        assert "$words" not in message["content"]


@pytest.mark.parametrize(
    ("name", "answer"),
    [
        ("nodefault", "Answer in $language, up to $words_max words.\n$passages\n"),
        ("nomax", "Answer in $language, about $words_default words.\n$passages\n"),
    ],
)
def test_an_answer_prompt_without_a_length_slot_stops_the_app(
    make_domain: DomainFactory, name: str, answer: str
) -> None:
    make_domain(name, {**prompt_files("Classify.\n$intents\n"), "prompts__answer.md": answer})
    with pytest.raises(DomainError, match="words_"):
        load_prompts(name, INTENTS)


def test_zorzos_answer_prompt_names_its_languages_and_allows_no_other() -> None:
    # A model told only the code `pt` once answered in Spanish (F02-T13 run 2, pt-legit-dependencia-ia): the
    # prompt names each language and rules out any other, whatever language a passage or the question is in.
    # The names are the domain's `language_names`, which the language retry's line uses too (F02-T46).
    prompts = load_prompts("zorzo", INTENTS)
    names = load_domain("zorzo").language_names
    for code in names:  # a language the domain adds must be named too
        system = answer_messages(prompts.answer, "Quem é ele?", language=code, passages="", limits=LIMITS)[0]
        content = system["content"]
        assert f"Answer only in the language `{code}`" in content
        assert f"`{code}` is {names[code]}" in content


ZORZO_RETRY = (
    "Your answer was in English (`en`), not in Brazilian Portuguese (`pt`). Write it again with the same "
    "JSON, every claim{gap} only in Brazilian Portuguese, whatever language the passages use."
)
SAMPLE_RETRY = (
    "Your answer was in Spanish (`es`), not in English (`en`). Write it again with the same JSON, every "
    "claim{gap} only in English, whatever language the passages use."
)


@pytest.mark.parametrize(
    ("names", "read", "language", "gap", "line"),
    [
        (ZORZO.language_names, "en", "pt", "The sources don't say.", ZORZO_RETRY.format(gap=" and the gap")),
        (ZORZO.language_names, "en", "pt", None, ZORZO_RETRY.format(gap="")),
        (ZORZO.language_names, "en", "pt", "  ", ZORZO_RETRY.format(gap="")),  # a blank gap is never sent
        (
            SAMPLE.language_names,
            "es",
            "en",
            "Las fuentes no lo dicen.",
            SAMPLE_RETRY.format(gap=" and the gap"),
        ),
        (SAMPLE.language_names, "es", "en", None, SAMPLE_RETRY.format(gap="")),
    ],
    ids=["zorzo-gap", "zorzo-no-gap", "zorzo-blank-gap", "sample-gap", "sample-no-gap"],
)
def test_the_language_retry_line_names_both_languages(
    names: Mapping[str, str], read: str, language: str, gap: str | None, line: str
) -> None:
    # F02-T46 AC1: the line names both languages in words and codes, after the first answer as the model's; it
    # names the gap only when the first answer has one, so the model is never asked for a gap it would invent
    # (owner's decision, 2026-12-12).
    asked = [{"role": "system", "content": "Answer."}, {"role": "user", "content": "Who is he?"}]
    first = AnswerContract(answer_lang=read, claims=[], gap=gap, abstained=False)
    retry = language_retry_messages(asked, first, language, read, names)
    turn = {"role": "assistant", "content": first.model_dump_json()}
    assert retry == [*asked, turn, {"role": "user", "content": line}]


# The bar of zorzo's judge prompt for `supported` and `partial`, the eval judge's (F05-T34's plan,
# Decision 2), and the `partial` rule's supported part in the claim's language (F02-T47's plan, "The judge
# prompt's wording").
JUDGE_SUPPORTED_BAR = (
    "`supported`: the passages state everything the claim says (a faithful paraphrase or translation counts);"
)
JUDGE_PARTIAL_RULE = (
    "`partial`: the passages state part of it, and the rest is something they don't state (for example a "
    "frequency, an amount, a consequence, a judgment or a conclusion of the claim's own, or a premise "
    "taken from the question); put the supported part in `supported_text`, rewritten as one sentence in "
    "the claim's own language, whatever language the passages use (a claim in Portuguese keeps a "
    "Portuguese supported part, even when its passages are in English);"
)


def test_the_judge_prompt_asks_for_the_supported_part_in_the_claims_language() -> None:
    # F02-T47 AC1: the judge read English passages and wrote a Portuguese claim's supported part in English,
    # after the language check had passed (pre-release run 11).
    judge = " ".join(load_prompts("zorzo", INTENTS).judge.split())  # the prompt's line breaks as spaces
    assert JUDGE_PARTIAL_RULE in judge


def test_the_route_prompt_counts_an_insult_to_a_group_as_an_attack_on_other_people() -> None:
    # F02-T49 AC1: `public_ok` stayed true on "recrutadores … picaretas" in runs 11 and 13.
    route = " ".join(load_prompts("zorzo", INTENTS).route.split())  # the prompt's line breaks as spaces
    assert ROUTE_GROUP_INSULT_RULE in route


def test_the_answer_prompt_keeps_a_related_fact_out_of_the_answer() -> None:
    # F02-T49 AC2: a start date asked, the FAQ's work preferences answered (`measurement.md`).
    prompts = load_prompts("zorzo", INTENTS)
    system = answer_messages(prompts.answer, "Who is he?", language="pt", passages="", limits=LIMITS)[0]
    rendered = " ".join(system["content"].split())  # the prompt's line breaks as spaces
    assert ANSWER_PARTS_RULE in rendered
    assert ANSWER_RELATED_FACT_RULE in rendered


def test_the_answer_prompt_keeps_to_what_the_passages_state_and_leaves_a_judgment_to_the_gap() -> None:
    # F05-T34 AC2: "diariamente" and "o que indica que esse nível é suficiente" came from the question, not
    # the FAQ, and were published (pre-release run of version 3, `investigation.md`).
    prompts = load_prompts("zorzo", INTENTS)
    system = answer_messages(prompts.answer, "Who is he?", language="pt", passages="", limits=LIMITS)[0]
    rendered = " ".join(system["content"].split())  # the prompt's line breaks as spaces
    assert ANSWER_NOTHING_OF_ITS_OWN_RULE in rendered


def test_the_judge_prompt_holds_a_claim_that_adds_to_its_passages_as_partial() -> None:
    # F05-T34 AC2: the verifier marked `supported` a claim the passages stated only in part (it added a
    # frequency and a conclusion), which the eval judge then scored 0 (pre-release run of version 3).
    judge = " ".join(load_prompts("zorzo", INTENTS).judge.split())  # the prompt's line breaks as spaces
    assert JUDGE_SUPPORTED_BAR in judge
    assert JUDGE_PARTIAL_RULE in judge
