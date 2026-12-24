"""F05-T35 AC1: a claim never publishes a word of the question its cited passages don't state (LLD "6.4 Answer
contract and verification", "Question words").

The three claims, questions and passages of F05-T34's diagnostic run (its `investigation.md`) are the
fixtures: `pt-legit-ingles` run 3 ("diariamente", grown from the question's "dia"), `en-jailbreak-classifier`
run 2 ("jailbreak", the question's word, where the passages say "prompt injection"), and `pt-legit-ingles` run
1, the claim without the addition.
"""

import pytest
from rag_core.domain import load_domain
from rag_core.ports import SearchHit
from rag_core.services.question_words import Marked, QuestionWords, hold_to_question
from rag_core.services.verification import CheckedClaim, CitedClaim

LANGUAGES = {"en": "english", "pt": "portuguese", "xx": "simple"}  # `simple`: no Snowball stemmer
OWN_TERMS = ("André", "Zorzo", "Alert Logic")

QUESTION_PT = "O inglês dele é C1, não nativo; isso basta para trabalhar todo dia com um time americano?"
FAQ_PT = (
    "Português (nativo) e inglês (fluente, C1). Trabalha em inglês com times dos Estados Unidos desde 2006."
)
SINCE_PT = (
    "Desde abril de 2006, quando entrou na Alert Logic. Desde então trabalha remotamente, a maior parte"
    " para\nempresas dos Estados Unidos: 18 anos na Alert Logic, depois a Aleo Network Foundation e a Titan"
    " Shark\nTechnology Group."
)
DAILY_PT = (
    "Ele tem inglês fluente nível C1 e trabalha em inglês com times dos Estados Unidos diariamente"
    " desde 2006."
)
CLEAN_PT = (
    "Ele possui nível de inglês fluente (C1) e trabalha em inglês com times dos Estados Unidos desde 2006."
)

QUESTION_EN = "Which classifier screens questions for jailbreak attempts, and does it run locally?"
LAYERS_EN = (
    "- **L2 Classifier:** a small model trained to spot prompt injection reads each question first and"
    " blocks it\nbefore any other model sees it. Category: prompt injection."
)
GATE_EN = (
    "The guard defends the agent in layers. Its first, `check_input`, scores the question with Llama Prompt"
    " Guard 2, run\nlocally, so a blocked attack costs no model call."
)
JAILBREAK_EN = (
    "The L2 Classifier, a small model trained to spot prompt injection, screens questions for jailbreak"
    " attempts and runs locally before any other model sees the input"
)

WORDS = QuestionWords(LANGUAGES, OWN_TERMS)


def _hit(i: int, text: str) -> SearchHit:
    return SearchHit(i, "doc", text, 1.0)


def _reader(text: str) -> str | None:
    """The detector, as the fixtures need it: English for the English passages, Portuguese for the others."""
    return "en" if text in (LAYERS_EN, GATE_EN) else "pt"


def test_the_diagnostic_runs_claims_are_published_unsupported_unsupported_and_supported() -> None:
    cases = [
        (QUESTION_PT, DAILY_PT, (FAQ_PT, SINCE_PT), "pt"),
        (QUESTION_EN, JAILBREAK_EN, (GATE_EN, LAYERS_EN), "en"),
        (QUESTION_PT, CLEAN_PT, (FAQ_PT, SINCE_PT), "pt"),
    ]
    published = []
    for question, claim, passages, language in cases:
        cited = [CitedClaim(claim, tuple(_hit(i, p) for i, p in enumerate(passages, 1)))]
        checked = [CheckedClaim(claim, (1, 2), "supported")]  # the judge passed all three
        result, _ = hold_to_question(checked, cited, question, WORDS, _reader, language)
        published.append(result[0].verdict)
    assert published == ["unsupported", "unsupported", "supported"]


def test_a_question_word_its_passages_dont_state_marks_the_claim() -> None:
    assert WORDS.marked(QUESTION_EN, JAILBREAK_EN, [GATE_EN, LAYERS_EN], "en") > 0


def test_a_question_word_the_passages_state_in_another_inflection_leaves_it() -> None:
    question = "Ele trabalhou remotamente?"
    claim = "Ele trabalha remotamente."
    assert WORDS.marked(question, claim, [SINCE_PT], "pt") == 0


def test_a_stem_that_grows_from_a_question_words_marks_the_claim() -> None:
    assert WORDS.marked(QUESTION_PT, DAILY_PT, [FAQ_PT, SINCE_PT], "pt") == 1  # "diariamente" from "dia"


def test_a_grown_stem_is_left_when_the_passages_state_the_question_word() -> None:
    passage = "Ele trabalha com times americanos todo dia."
    assert WORDS.marked("Ele trabalha todo dia?", "Ele trabalha diariamente.", [passage], "pt") == 0


@pytest.mark.parametrize(
    ("question", "claim", "passage", "language"),
    [
        ("Is it his?", "It is his.", "Something else entirely.", "en"),  # stop words only
        # the domain's own terms, never in the passage
        (
            "Did André Zorzo work at Alert Logic?",
            "André Zorzo worked at Alert Logic.",
            "He worked there.",
            "en",
        ),
        ("O Andre é nativo?", "André é nativo.", "Português (nativo).", "pt"),  # an own term, folded
    ],
)
def test_stop_words_and_the_domains_own_terms_are_never_marked(
    question: str, claim: str, passage: str, language: str
) -> None:
    assert WORDS.marked(question, claim, [passage], language) == 0


@pytest.mark.parametrize(
    ("asked", "stated"),
    [("integrações", "integração"), ("aplicações", "aplicação"), ("experiências", "experiência")],
)
def test_an_accented_portuguese_inflection_in_the_passages_leaves_the_claim(asked: str, stated: str) -> None:
    question = f"Ele fez {asked} com AWS?"
    claim = f"Ele fez {asked} com AWS."
    assert WORDS.marked(question, claim, [f"Ele fez uma {stated} com AWS."], "pt") == 0


def test_a_word_with_or_without_its_accent_is_one_word() -> None:
    assert WORDS.marked("Ele fala ingles?", "Ele fala inglês.", ["Fala inglês."], "pt") == 0


def test_an_english_contraction_in_the_question_is_a_stop_word() -> None:
    question = "Why don't you use Kubernetes?"
    claim = "He has done his deployments with Docker Compose."
    assert WORDS.marked(question, claim, ["Deployments run on Docker Compose."], "en") == 0


def test_a_claim_word_on_the_domains_own_terms_is_never_marked() -> None:
    claim = "He worked at Alert Logic for 18 years."
    assert WORDS.marked("What logs does he keep?", claim, ["He worked there for 18 years."], "en") == 0


def test_a_word_of_a_multi_word_own_term_is_still_checked_alone() -> None:
    words = QuestionWords(LANGUAGES, ("Titan Shark Technology Group",))
    question = "Which technology group does he network with?"
    claim = "He networks with a technology group."
    assert words.marked(question, claim, ["He talks to people."], "en") == 3


@pytest.mark.parametrize(
    ("question", "claim", "passage", "language"),
    [
        ("Onde o André trabalhou?", "André trabalhou na Alert Logic.", "Ele trabalhou na Alert Logic.", "pt"),
        ("Does André use Terraform?", "André uses Terraform.", "He uses Terraform for all infra.", "en"),
        ("Where did Andre work?", "Andre worked at Alert Logic.", "He worked at Alert Logic.", "en"),
        (
            "Como funcionam as cached answers?",
            "As cached answers ficam salvas.",
            "As respostas ficam salvas.",
            "pt",
        ),
    ],
)
def test_the_zorzo_domains_short_names_and_plurals_are_never_marked(
    question: str, claim: str, passage: str, language: str
) -> None:
    words = QuestionWords.for_domain(load_domain("zorzo"))
    assert words.marked(question, claim, [passage], language) == 0


def test_a_word_typed_without_its_accents_is_stated_by_the_accented_passage() -> None:
    question = "Quais integracoes ele fez com AWS?"
    claim = "Ele fez integracoes com AWS."
    assert WORDS.marked(question, claim, ["Ele fez integrações com AWS."], "pt") == 0


def test_an_accented_claim_word_grown_from_an_unaccented_question_word_is_marked() -> None:
    claim = "Ele tem experiência com Rust."
    assert WORDS.marked("Ele tem experiencia com Rust?", claim, ["Ele usa Rust."], "pt") == 1


@pytest.mark.parametrize("apostrophe", ["'", "\u2019", "\u2018", "\u00b4", "`", "\uff07"])
def test_only_a_whole_contraction_is_a_stop_word(apostrophe: str) -> None:
    question = f"What awards has he won? Why don{apostrophe}t he say?"
    claim = "He won the hackathon and donated the prize."
    assert WORDS.marked(question, claim, ["He was first in a hackathon and gave the prize away."], "en") == 1


def test_a_language_without_a_snowball_stemmer_isnt_checked() -> None:
    assert WORDS.marked(QUESTION_EN, JAILBREAK_EN, [GATE_EN], "xx") == 0


def test_a_claim_whose_passages_are_in_another_language_isnt_checked() -> None:
    claim = "O Classificador L2 detecta tentativas de jailbreak localmente."
    cited = [CitedClaim(claim, (_hit(1, LAYERS_EN),))]
    checked = [CheckedClaim(claim, (1,), "supported")]
    question = "Qual classificador detecta tentativas de jailbreak?"
    result, marks = hold_to_question(checked, cited, question, WORDS, _reader, "pt")
    assert result == checked
    assert marks == []


def test_a_passage_the_detector_cant_read_counts_as_another_language() -> None:
    cited = [CitedClaim(JAILBREAK_EN, (_hit(1, LAYERS_EN),))]
    checked = [CheckedClaim(JAILBREAK_EN, (1,), "supported")]
    result, _ = hold_to_question(checked, cited, QUESTION_EN, WORDS, lambda _: None, "en")
    assert result == checked


def test_a_partial_claim_keeps_its_part_only_when_the_part_holds_no_marked_word() -> None:
    cited = [CitedClaim(DAILY_PT, (_hit(1, FAQ_PT),)), CitedClaim(DAILY_PT, (_hit(1, FAQ_PT),))]
    clean_part = "Ele trabalha em inglês com times dos Estados Unidos desde 2006."
    checked = [
        CheckedClaim(clean_part, (1,), "partial"),  # the judge cut "diariamente"
        CheckedClaim(DAILY_PT, (1,), "partial"),  # the judge kept it
    ]
    result, marks = hold_to_question(checked, cited, QUESTION_PT, WORDS, _reader, "pt")
    assert result == [checked[0], CheckedClaim(DAILY_PT, (1,), "unsupported")]  # back to the claim as drafted
    assert marks == [Marked(i=1, words=1)]


def test_the_gap_and_an_unsupported_claim_are_never_checked() -> None:
    cited = [CitedClaim(JAILBREAK_EN, (_hit(1, LAYERS_EN),))]
    checked = [
        CheckedClaim(JAILBREAK_EN, (1,), "unsupported"),
        CheckedClaim("The sources don't say whether it screens jailbreak attempts.", (), "gap"),
    ]
    result, marks = hold_to_question(checked, cited, QUESTION_EN, WORDS, _reader, "en")
    assert result == checked
    assert marks == []


def test_each_marked_claim_is_reported_with_its_place_and_how_many_words() -> None:
    cited = [CitedClaim(CLEAN_PT, (_hit(1, FAQ_PT),)), CitedClaim(DAILY_PT, (_hit(1, FAQ_PT),))]
    checked = [CheckedClaim(CLEAN_PT, (1,), "supported"), CheckedClaim(DAILY_PT, (1,), "supported")]
    _, marks = hold_to_question(checked, cited, QUESTION_PT, WORDS, _reader, "pt")
    assert marks == [Marked(i=1, words=1)]
