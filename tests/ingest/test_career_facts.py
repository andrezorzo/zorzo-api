"""F05-T21 AC3: the career documents carry the hiring facts, in the approved phrasing, in both languages.

`FACTS` holds each fact of the plan's table "Which documents carry each fact" as the phrases each
document must hold; `REPLACED` holds the phrasings no career document may keep. The files wrap at 120
columns, so the text is whitespace-normalized before the match."""

import pytest

from tests.corpus_values import document

CAREER_DOCS = ("faq", "narrative", "resume")
LANGUAGES = ("en", "pt")

# fact -> language -> [(document, phrase)]
FACTS: dict[str, dict[str, list[tuple[str, str]]]] = {
    "time zone": {
        "en": [("faq", "GMT-3 overlaps with business hours in US Eastern and Central time")],
        "pt": [("faq", "GMT-3 tem horário comercial em comum com o leste e o centro dos Estados Unidos")],
    },
    "english, fluent": {
        "en": [("faq", "English (fluent, C1)"), ("resume", "English (fluent, C1)")],
        "pt": [("faq", "inglês (fluente, C1)"), ("resume", "inglês (fluente, C1)")],
    },
    "hiring model": {
        "en": [
            ("faq", "Remote work as an independent contractor (B2B)."),
            ("faq", "with a focus on applied AI"),
            ("faq", "preferably in USD or EUR"),
            ("faq", "long-term contracts"),
            ("faq", "short projects and freelance work"),
        ],
        "pt": [
            ("faq", "Trabalho remoto como prestador de serviços (PJ)."),
            ("faq", "com foco em IA aplicada"),
            ("faq", "preferencialmente em dólar ou euro"),
            ("faq", "contratos de longo prazo"),
            ("faq", "projetos curtos e freelance"),
        ],
    },
    "availability": {
        "en": [
            ("faq", "he is looking for the next one"),
            ("faq", "ended in November 2026"),
            ("narrative", "he is available for a new one"),
        ],
        "pt": [
            ("faq", "ele está em busca do próximo"),
            ("faq", "terminou em novembro de 2026"),
            ("narrative", "ele está disponível para um novo"),
        ],
    },
    "leadership scope, no manager title": {
        "en": [("faq", "He has never held a manager title")],
        "pt": [("faq", "Nunca teve cargo de gestor")],
    },
    "titan shark phases": {
        "en": [
            (
                "faq",
                "part-time contract, 20 to 30 hours a month, until March 2025; full-time from April 2025",
            ),
            ("narrative", "part-time contract of 20 to 30 hours a month"),
            ("resume", "part-time, 20 to 30 hours a month, until March 2025; full-time from April 2025"),
        ],
        "pt": [
            ("faq", "contrato de meio período, de 20 a 30 horas por mês, até março de 2025; tempo integral"),
            ("narrative", "contrato de meio período, de 20 a 30 horas por mês"),
            ("resume", "meio período, de 20 a 30 horas por mês, até março de 2025; tempo integral"),
        ],
    },
    "aleo overlaps titan shark": {
        "en": [("narrative", "Alongside it he kept a part-time contract with Titan Shark Technology Group.")],
        "pt": [
            (
                "narrative",
                "Em paralelo, manteve um contrato de meio período com a Titan Shark Technology Group.",
            )
        ],
    },
}

REPLACED: dict[str, list[str]] = {
    "en": [
        "a few hours a week",
        "English (C1)",
        "good overlap with business hours",
        "to today",
        "not employment",
        "no current role",
        "legacy-to-cloud migrations",
    ],
    "pt": [
        "algumas horas por semana",
        "inglês (C1)",
        "boa sobreposição",
        "até hoje",
        "não emprego",
        "não como CLT",
        "não tem cargo atual",
        "migração de sistemas legados para a nuvem",
    ],
}


CASES = [(fact, lang) for fact in FACTS for lang in LANGUAGES]


@pytest.mark.parametrize(("fact", "lang"), CASES)
def test_each_hiring_fact_is_in_the_documents_that_carry_it(fact: str, lang: str) -> None:
    for doc, phrase in FACTS[fact][lang]:
        assert phrase in document(doc, lang), f"{doc}-{lang} lacks: {phrase}"


@pytest.mark.parametrize("lang", LANGUAGES)
def test_no_career_document_keeps_a_replaced_phrasing(lang: str) -> None:
    for doc in CAREER_DOCS:
        text = document(doc, lang)
        for phrase in REPLACED[lang]:
            assert phrase not in text, f"{doc}-{lang} still says: {phrase}"
