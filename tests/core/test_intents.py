"""ADR 0011, F01-T06 and F01-T14: the intents, what each one does and how `route` learns them come from the
domain package, not the core."""

import re
from importlib.resources import files
from typing import get_args

import pytest
from pydantic import ValidationError
from rag_core.domain import (
    DomainError,
    Intent,
    build_registry,
    check_contact,
    check_domain,
    load_domain,
    load_intents,
    load_prompts,
    load_tools,
    tool_ports,
)
from rag_core.ingest.frontmatter import parse
from rag_core.limits import load_limits
from rag_core.services.route import route_schema

from tests.conftest import CORPUS, ROOT, DomainFactory, named_in_core

ROUTED = {"standalone_question": "q", "language": "en", "follow_up": False, "public_ok": True}
ZORZO = load_domain("zorzo")
ZORZO_KINDS = ZORZO.document_kinds
CONTACT = ZORZO.contact
STAGES = ("route", "assess", "reformulate", "answer", "judge", "repair")
ANSWER = "Answer in $language, in $words_default words (up to $words_max).\n$passages\n"  # its four slots
TOOLS = "Pick tools.\n$tools\n$passages\n"  # its two slots
# A project document's title: the project's name, then this separator, then what it is.
TITLE_SEPARATOR = " — "


def prompt_files(route: str) -> dict[str, str]:
    """The seven prompt files, keyed for `make_domain`, with the given `route.md`."""
    files = {f"prompts__{stage}.md": f"{stage} prompt\n" for stage in STAGES}
    return files | {"prompts__route.md": route, "prompts__answer.md": ANSWER, "prompts__tools.md": TOOLS}


def test_the_domain_declares_its_intents_and_their_rules() -> None:
    intents = load_intents("zorzo", ZORZO_KINDS)
    assert intents["career_fact"].kinds == ("faq",)
    assert intents["off_topic"].action == "decline"
    assert intents["about_andre"].kinds == () and intents["about_andre"].action == "answer"


def test_the_domain_declares_its_contact_options_and_link_hosts() -> None:
    assert [(o.label, o.url) for o in CONTACT] == [
        ("LinkedIn", "https://www.linkedin.com/in/andrezorzo"),
        ("GitHub", "https://github.com/andrezorzo"),
        ("Email", "mailto:andre_zorzo@yahoo.com"),
        ("Instagram", "https://www.instagram.com/zorzo.dev.br/"),
    ]
    assert ZORZO.link_hosts == ("zorzo.dev.br", "github.com", "linkedin.com")
    assert load_intents("zorzo", ZORZO_KINDS)["contact"].action == "contact"


def test_a_contact_intent_needs_contact_options(make_domain: DomainFactory) -> None:
    name = make_domain(
        "nocontact", {"intents.yaml": "reach: {action: contact, description: Reach him.}\n"}, from_sample=True
    )
    intents = load_intents(name, ("faq",))
    with pytest.raises(DomainError, match="contact"):
        check_domain(load_domain(name), intents)  # the sample domain declares no contact options
    check_domain(ZORZO, load_intents("zorzo", ZORZO_KINDS))


def test_route_accepts_only_the_domains_intents() -> None:
    schema = route_schema(("billing", "other"))
    assert schema.model_validate({**ROUTED, "intent": "billing"}).intent == "billing"
    assert schema.model_json_schema()["properties"]["intent"]["enum"] == ["billing", "other"]
    with pytest.raises(ValidationError):
        schema.model_validate({**ROUTED, "intent": "career_fact"})


def test_the_core_names_no_domain_intent() -> None:
    # `contact` is also the name of an action (the core's own vocabulary), so only the other names count.
    intents = load_intents("zorzo", ZORZO_KINDS)
    assert named_in_core(set(intents) - set(get_args(Intent.model_fields["action"].annotation))) == {}


def test_an_intent_reads_the_domains_own_kinds(make_domain: DomainFactory) -> None:
    name = make_domain("billing", {"intents.yaml": "invoices: {kinds: [invoice], description: Invoices.}\n"})
    assert load_intents(name, ("invoice",))["invoices"].kinds == ("invoice",)


@pytest.mark.parametrize(
    ("name", "yaml_text", "error"),
    [
        # a kind the domain doesn't declare (a misspelling, or another domain's kind)
        ("misspelled", "career_fact: {kinds: [faqs], description: Facts.}\n", "faqs"),
        # a bare YAML keyword read as a boolean
        ("keyword", "no: {description: No.}\nother: {description: Other.}\n", "must be strings"),
        ("undescribed", "other: {}\n", "description"),  # route could not tell the model what it means
    ],
    ids=["misspelled", "keyword", "undescribed"],
)
def test_bad_intents_stop_the_app(make_domain: DomainFactory, name: str, yaml_text: str, error: str) -> None:
    make_domain(name, {"intents.yaml": yaml_text})
    with pytest.raises(DomainError, match=error):
        load_intents(name, ("faq",))


def test_the_route_prompt_lists_the_domains_intents(make_domain: DomainFactory) -> None:
    name = make_domain("listed", prompt_files("Classify.\n$intents\nReturn JSON.\n"))
    intents = {
        "invoices": Intent(description="Questions about invoices."),
        "other": Intent(description="Anything else."),
    }
    route = load_prompts(name, intents).route
    assert route == (
        "Classify.\n- `invoices`: Questions about invoices.\n- `other`: Anything else.\nReturn JSON.\n"
    )


@pytest.mark.parametrize(
    ("name", "route"),
    [
        ("unslotted", "Classify into: a, b.\n"),  # the intents would never reach the model
        (
            "overslotted",
            "Classify.\n$intents\nThe question is $question.\n",
        ),  # sent as `$question`, literally
    ],
)
def test_a_route_prompt_without_exactly_the_intents_slot_stops_the_app(
    make_domain: DomainFactory, name: str, route: str
) -> None:
    make_domain(name, prompt_files(route))
    with pytest.raises(DomainError, match="intents"):
        load_prompts(name, {"a": Intent(description="A.")})


def test_the_prompts_name_no_intent() -> None:
    names = load_intents("zorzo", ZORZO_KINDS)
    for path in files("domain_zorzo").joinpath("prompts").iterdir():
        text = path.read_text()
        assert not [n for n in names if re.search(rf"\b{re.escape(n)}\b", text)], path.name


# -- F04-T01: the tools an intent declares ----------------------------------------------------------------


def test_zorzos_intents_declare_the_specs_tools() -> None:
    """F04-T02 AC4: the spec's tools of each intent."""
    intents = load_intents("zorzo", ZORZO_KINDS)
    assert {name: intent.tools for name, intent in intents.items()} == {
        "career_fact": (),
        "about_andre": ("get_document", "search_corpus"),
        "about_system": ("get_document", "search_corpus"),
        "projects_live": ("list_projects", "get_document", "search_corpus"),
        "contact": ("contact_options",),
        "off_topic": (),
    }


def test_an_intent_naming_a_tool_the_registry_lacks_stops_the_app(make_domain: DomainFactory) -> None:
    name = make_domain("toolless", {"intents.yaml": "other: {description: Other., tools: [no_such_tool]}\n"})
    intents = load_intents(name, ("faq",))
    ports = tool_ports(ZORZO, None, None, (), load_limits(ROOT / "config/limits.yaml"))  # type: ignore[arg-type]
    with pytest.raises(DomainError, match="no_such_tool"):
        build_registry(name, intents, ports)  # the package has no `tools` module: no tool at all
    zorzo = build_registry("zorzo", load_intents("zorzo", ZORZO_KINDS), ports)
    assert zorzo.names == {"get_document", "list_projects", "search_corpus", "contact_options"}


@pytest.mark.parametrize(
    ("name", "tools"),
    [
        ("contactnotool", "[]"),
        ("contacttwotools", "[contact_options, list_projects]"),
        ("contactargument", "[get_document]"),
    ],
    ids=["no tool", "two tools", "a tool that takes an argument"],
)
def test_a_contact_intent_declares_one_tool_with_no_argument(
    make_domain: DomainFactory, name: str, tools: str
) -> None:
    """F04-T02 AC3: the core calls the `contact` intent's one tool, with no argument."""
    make_domain(
        name, {"intents.yaml": f"reach: {{action: contact, description: Reach him., tools: {tools}}}\n"}
    )
    ports = tool_ports(ZORZO, None, None, (), load_limits(ROOT / "config/limits.yaml"))  # type: ignore[arg-type]
    zorzo_tools = load_tools("zorzo", ports)
    with pytest.raises(DomainError, match="contact"):
        check_contact(name, load_intents(name, ("faq",)), zorzo_tools)
    check_contact("zorzo", load_intents("zorzo", ZORZO_KINDS), zorzo_tools)


@pytest.mark.parametrize(
    ("name", "tools"),
    [
        ("toolsunslotted", "Pick tools.\n$tools\n"),
        ("toolsoverslotted", "Pick.\n$tools\n$passages\n$question\n"),
    ],
)
def test_a_tools_prompt_without_exactly_its_slots_stops_the_app(
    make_domain: DomainFactory, name: str, tools: str
) -> None:
    make_domain(name, {**prompt_files("Classify.\n$intents\n"), "prompts__tools.md": tools})
    with pytest.raises(DomainError, match=r"tools\.md"):
        load_prompts(name, {"a": Intent(description="A.")})


# -- F02-T49: route knows his projects and his start date -------------------------------------------------


def test_zorzos_projects_intent_names_every_project_of_the_corpus() -> None:
    # F02-T49 AC3: route declined Battle of the Bits questions as someone else's project.
    metas = [parse(path.read_text())[0] for path in sorted(CORPUS.glob("*.md"))]
    names = {meta.title.split(TITLE_SEPARATOR)[0] for meta in metas if meta.status is not None}
    assert names  # the corpus has projects
    description = load_intents("zorzo", ZORZO_KINDS)["projects_live"].description
    assert [name for name in sorted(names) if name not in description] == []


def test_zorzos_career_intent_names_a_start_date() -> None:
    # F02-T49 AC3: "when could he start" routed elsewhere and declined.
    assert "when he could start" in load_intents("zorzo", ZORZO_KINDS)["career_fact"].description
