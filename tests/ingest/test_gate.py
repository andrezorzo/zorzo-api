"""F01-T02 AC1: the gate's PII pass, front matter parsing and secret scan, each in isolation; F01-T14 AC1 and
AC3: the kinds and languages a document may declare come from the domain; F04-T02 AC1: a project's status;
F04-T09 AC4 and AC5: no image in a document's text, and a post's series and part; F05-T28 AC1: nothing outside
the code changes what the secret scan reports."""

import time
from pathlib import Path

import pytest
from rag_core.adapters.gitleaks import RULES, GitleaksError, GitleaksScanner
from rag_core.domain import DomainConfig, load_domain
from rag_core.ingest.frontmatter import FrontMatterError, parse
from rag_core.ingest.gate import check, personal_data
from rag_core.ports import Finding

VALID = "doc_key: d\ntitle: T\nkind: faq\nlang: en\nauthority: 1\nreviewed_by_owner: true\n"
ZORZO = load_domain("zorzo")


@pytest.mark.parametrize(
    "text",
    [
        "Call +1 415 555 1234.",
        "Call (415) 555-1234.",
        "Ligue 11 98765-4321.",
        "Ligue (11) 98765-4321.",
        "Ligue +55 11 98765-4321.",
    ],
)
def test_finds_phone_numbers(text: str) -> None:
    assert "pii:phone" in personal_data(text)


@pytest.mark.parametrize("text", ["From 2015-2020 he led 12 teams.", "Version 1.2.3, port 8000."])
def test_leaves_years_and_numbers_alone(text: str) -> None:
    assert personal_data(text) == []


def test_finds_emails_but_not_asset_names() -> None:
    assert personal_data("Write to joao.silva@gmail.com") == ["pii:email"]


@pytest.mark.parametrize(
    "text",
    [
        "![logo](img/logo@2x.png)",
        "logo@2x-dark.png",
        "logo@1.5x.png",
        "favicon@2x.ico",
        "pkg@1.0.0-beta.1",
        "react@18.2.0",
    ],
)
def test_leaves_asset_names_and_versions_alone(text: str) -> None:
    assert personal_data(text) == []


def test_allowlist_matches_regardless_of_case() -> None:
    assert personal_data("Andre_Zorzo@Yahoo.com", ["andre_zorzo@yahoo.com"]) == []


def test_parses_windows_line_endings_and_a_closing_line_at_the_end() -> None:
    meta, body = parse(("---\n" + VALID + "---\n# T\n\ntext\n").replace("\n", "\r\n"))
    assert meta.doc_key == "d" and "text" in body
    meta, body = parse("---\n" + VALID + "---")
    assert body == ""


@pytest.mark.parametrize("head", ["", "- a list\n", "just a string\n"])
def test_rejects_front_matter_that_is_not_a_mapping(head: str) -> None:
    with pytest.raises(FrontMatterError):
        parse(f"---\n{head}---\nbody\n")


async def test_a_gitleaksignore_in_the_working_directory_doesnt_hide_a_secret(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    folder = tmp_path / "corpus"
    folder.mkdir()
    key = "sk-proj-" + "aB3dE5gH7jK9mN1pQ3sT5vW7yZ2bD4fH6jL8nP0r"  # made up, never a real key
    (folder / "leak.md").write_text(f'config: openai_api_key = "{key}"\n')
    scanner = GitleaksScanner()
    found = await scanner.scan(folder)
    fingerprints = [f"{folder}/leak.md:{f.rule.removeprefix('secret:')}:1" for f in found]
    assert fingerprints  # the plain folder has its finding
    (tmp_path / ".gitleaksignore").write_text("\n".join(fingerprints) + "\n")
    monkeypatch.chdir(tmp_path)
    assert [f.file for f in await scanner.scan(folder)] == ["leak.md"]


def test_the_scan_rules_folder_holds_no_ignore_file() -> None:
    # The scan points gitleaks' ignore-file lookup at this folder, so it must stay without one.
    assert not (RULES.parent / ".gitleaksignore").exists()


async def test_a_failed_scan_is_an_error_not_a_clean_result(tmp_path: Path) -> None:
    with pytest.raises(GitleaksError):
        await GitleaksScanner().scan(tmp_path / "missing")


@pytest.mark.parametrize(
    "text",
    [
        "[cv](files/joao.silva@gmail.com.pdf)",
        "joao@gmail.com-cv.pdf",
        "ana@mail.zip.com.br",
        "ana@studio.gif-art.com",
        "ana@3x.com.br",
        "joe@2x.io",
        "x@1.2.example.com",
        "x@1.2.3.example.com",
        "![](img/joe@2x.io.png)",
        # Fails closed: a retina name with an extra label can't be told from an address in a file name.
        "icon@2x.dark.png",
        "user@host@example.com",
        "_joao@gmail.com_",
        "x@1.2.3-mail.com",
        # Fails closed: a version suffix ending in a letter label is read as a host.
        "pkg@1.0.0-beta.rc",
    ],
)
def test_finds_emails_that_look_like_asset_names(text: str) -> None:
    assert personal_data(text) == ["pii:email"]


def test_finds_emails_whose_domain_starts_with_a_digit() -> None:
    assert personal_data("Mail li@163.com or x@1und1.de or a@1password.com") == ["pii:email"]


@pytest.mark.parametrize(
    "text", ["Ligue 11 98765 4321.", "Ligue 11 987654321.", "Ligue 11 9 8765-4321.", "Ligue 11-98765-4321."]
)
def test_finds_brazilian_mobiles(text: str) -> None:
    assert "pii:phone" in personal_data(text)


@pytest.mark.parametrize(
    "text",
    [
        "+55\u00a011\u00a098765-4321",
        "(11)\u00a098765-4321",
        "contato: +55 (11)\n98765-4321",
        "(11)\n98765 4321",
        "(11)\r\n98765-4321",
        "- contato: (11)\n  98765-4321",
        "(11) \n98765-4321",
        "11\u202f98765\u20094321",
        "+55\u202f11\u202f98765\u20094321",
        "(11)\u200998765-4321",
        "**(11)** 98765-4321",
        "_(11)_ 98765-4321",
        "\\(11\\) 98765-4321",
        "(11)&nbsp;98765-4321",
        "11\u200d98765\u200d4321",
        # Fails closed: a wrapped issue number can't be told from a wrapped phone.
        "issue 42\n91234-5678",
    ],
)
def test_finds_phones_across_odd_spaces_and_a_wrapped_line(text: str) -> None:
    assert "pii:phone" in personal_data(text)


@pytest.mark.parametrize(
    "text",
    ["port 8080 and 9090", "released on 2024-11-24", "commit a11987654321b", "sha256 3f2a4155550132ff9e"],
)
def test_leaves_plain_numbers_alone(text: str) -> None:
    assert personal_data(text) == []


def test_an_impossible_date_is_a_front_matter_problem() -> None:
    with pytest.raises(FrontMatterError):
        parse("---\n" + VALID + "updated: 2024-13-45\n---\nbody\n")


def test_a_project_declares_its_status_and_link() -> None:
    meta, _ = parse("---\n" + VALID + "status: paused\nsource_url: https://example.org/p\n---\nbody\n")
    assert (meta.status, str(meta.source_url)) == ("paused", "https://example.org/p")
    assert parse("---\n" + VALID + "---\nbody\n")[0].status is None


def test_a_status_outside_the_four_is_refused() -> None:
    with pytest.raises(FrontMatterError, match=r"\(status\)"):
        parse("---\n" + VALID + "status: dormant\nsource_url: https://example.org/p\n---\nbody\n")


def test_a_status_without_a_source_url_is_refused() -> None:
    with pytest.raises(FrontMatterError, match=r"\(source_url\)"):
        parse("---\n" + VALID + "status: active\n---\nbody\n")


def test_an_unknown_key_is_reported_without_its_name() -> None:
    with pytest.raises(FrontMatterError) as caught:
        parse("---\n" + VALID + "joao.silva@gmail.com: true\n---\nbody\n")
    assert "joao" not in str(caught.value)


def test_deeply_nested_front_matter_is_a_problem_not_a_crash() -> None:
    with pytest.raises(FrontMatterError):
        parse("---\nx: " + "[" * 5000 + "\n---\nbody\n")


class NoSecrets:
    async def scan(self, folder: Path) -> list[Finding]:
        return []


async def test_reads_a_file_saved_with_a_byte_order_mark(tmp_path: Path) -> None:
    (tmp_path / "bom.md").write_bytes(("﻿---\r\n" + VALID + "---\r\n# T\r\n\r\ntext\r\n").encode())
    documents, problems = await check(tmp_path, NoSecrets(), ZORZO)
    assert problems == [] and documents[0].meta.doc_key == "d"


def test_allowlisted_contacts_match_across_spaces_and_a_trailing_plus() -> None:
    allow = ["+55 11 98765-4321", "andre_zorzo@yahoo.com"]
    assert personal_data("+55\u00a011\u00a098765-4321 and +55 11\n98765-4321", allow) == []
    assert personal_data("andre_zorzo@yahoo.com+", allow) == []


def test_a_long_token_without_an_at_sign_is_scanned_quickly() -> None:
    started = time.perf_counter()
    personal_data("a" * 50_000)
    assert time.perf_counter() - started < 1.0


def test_finds_a_phone_after_a_long_run_of_numbers() -> None:
    assert personal_data("1 " * 70_000 + "(11) 98765-4321") == ["pii:phone"]


def test_an_allowlisted_number_doesnt_cover_the_same_digits_in_another_country() -> None:
    # +1 415-555-0132 is allowlisted; the Curitiba number with the same digits is someone else's.
    assert personal_data("(41) 5555-0132", ["+1 415-555-0132"]) == ["pii:phone"]
    assert personal_data("+1 (415) 555-0132", ["+1 415-555-0132"]) == []


def test_the_allowlist_can_be_any_iterable() -> None:
    assert personal_data("(11) 98765-4321", (a for a in ["+55 11 98765-4321"])) == []


@pytest.mark.parametrize(
    ("text", "allow"),
    [
        ("(11) 98765-4321", "(11) 98765-4321"),  # the exact string, national format
        ("(415) 555-0132", "+1 415-555-0132"),  # any region's reading of the match
    ],
)
def test_an_allowlist_entry_covers_its_own_number(text: str, allow: str) -> None:
    assert personal_data(text, [allow]) == []


@pytest.mark.parametrize("text", ["+5511987654321", "tel:+5511987654321", "11987654321", "(11) 98765-4321"])
def test_an_allowlisted_phone_covers_its_compact_forms(text: str) -> None:
    assert personal_data(text, ["+55 11 98765-4321"]) == []


@pytest.mark.parametrize("text", ["contato_11987654321", "**Tel**11 98765-4321"])
def test_markup_next_to_a_phone_doesnt_hide_it(text: str) -> None:
    assert personal_data(text) == ["pii:phone"]


@pytest.mark.parametrize("text", ["**11** **98765-4321**", "Tel: **(11)** **98765-4321**"])
def test_finds_a_phone_with_each_group_emphasized(text: str) -> None:
    assert personal_data(text) == ["pii:phone"]


def test_an_allowlisted_number_from_another_country_covers_its_national_form() -> None:
    assert personal_data("(416) 555-0132", ["+1 416 555 0132"]) == []


@pytest.mark.parametrize(
    "text",
    [
        "123     11 98765-4321",
        "CEP 01310-100     11 98765-4321",
        "**Ref 2024** **11 98765-4321**",
        "Ref 2024 11 98765-4321",
        "123 11 98765-4321 456",
        "1999  2024     415 555 0132",
        "<b>11</b> <b>98765-4321</b>",
        "`11` `98765-4321`",
        "11&#42;98765-4321",
    ],
)
def test_finds_a_phone_after_other_numbers_or_inside_markup(text: str) -> None:
    assert personal_data(text) == ["pii:phone"]


@pytest.mark.parametrize(
    "text",
    [
        "Contato: <tel:+5511987654321>",
        "Fale com <+55 11 98765-4321>",
        "&lt;11 98765-4321&gt;",
        "1 2 3 4 5 6 7 8 9 10 11 12 13 (11)      98765-4321",
        "1 2 3 4 5 6 7 8 9 10 11 12 13 +55      11      98765-4321",
        "Ref 2024 11 98765-4321\n\n1 2 3 4 5 6 7 8 9 10 11 12 13",
        "Ref 2024 11 9 87 65 43 21",
    ],
)
def test_finds_phones_in_brackets_wide_spacing_and_long_groupings(text: str) -> None:
    assert personal_data(text) == ["pii:phone"]


@pytest.mark.parametrize("text", ["Item 11\n\n* 98765-4321 units", "Total 11\n\n98765-4321 units"])
def test_numbers_in_separate_paragraphs_dont_join(text: str) -> None:
    assert personal_data(text) == []


@pytest.mark.parametrize("text", ["a" + " " * 40_000 + "b", "\n" * 40_000, "+-" * 20_000 + "x"])
def test_long_padding_is_scanned_quickly(text: str) -> None:
    started = time.perf_counter()
    personal_data(text)
    assert time.perf_counter() - started < 2.0


def test_an_unclosed_angle_bracket_doesnt_swallow_the_paragraphs_after_it() -> None:
    assert personal_data("Escreva <nome aqui\n\nLigue 11 98765-4321\n\nfim>") == ["pii:phone"]


def test_tables_of_small_numbers_are_scanned_quickly() -> None:
    started = time.perf_counter()
    personal_data("1 2 3 4 5 6 7 8 9 10 11 12 x " * 100)  # about 0.7 s on a laptop: room for a slow CI runner
    assert time.perf_counter() - started < 3.0


def document(kind: str = "faq", lang: str = "en", doc_key: str = "d") -> str:
    return (
        "---\n"
        + VALID.replace("kind: faq", f"kind: {kind}")
        .replace("lang: en", f"lang: {lang}")
        .replace("doc_key: d", f"doc_key: {doc_key}")
        + "---\n# T\n"
    )


async def test_a_kind_the_domain_doesnt_declare_is_a_front_matter_problem(tmp_path: Path) -> None:
    (tmp_path / "manual.md").write_text(document(kind="manual"))
    _, [problem] = await check(tmp_path, NoSecrets(), ZORZO)
    assert problem.file == "manual.md"
    # The field and the domain's kinds, never the value: a value could be what the gate protects.
    assert problem.rule == (
        "invalid front matter (kind); "
        "the domain's kinds: resume, narrative, faq, repo, project_doc, site_doc, post"
    )


async def test_a_language_the_domain_doesnt_declare_is_a_front_matter_problem(tmp_path: Path) -> None:
    (tmp_path / "doc.md").write_text(document(lang="es"))
    _, [problem] = await check(tmp_path, NoSecrets(), ZORZO)
    assert problem.rule == "invalid front matter (lang); the domain's languages: en, pt"


async def test_a_doc_key_ending_in_another_declared_language_is_a_front_matter_problem(
    tmp_path: Path,
) -> None:
    (tmp_path / "faq.md").write_text(document(lang="en", doc_key="faq-pt"))
    _, [problem] = await check(tmp_path, NoSecrets(), ZORZO)
    # It would pair the wrong files as mirrored documents (LLD "6.3 Agent run"); the field, never the value.
    assert problem.rule == (
        "invalid front matter (doc_key); it ends in a language other than the document's lang"
    )


@pytest.mark.parametrize("doc_key", ["faq-en", "faq-es", "faq", "pt"])
async def test_a_doc_key_ending_in_its_own_or_no_declared_language_passes(
    tmp_path: Path, doc_key: str
) -> None:
    (tmp_path / "faq.md").write_text(document(lang="en", doc_key=doc_key))
    _, problems = await check(tmp_path, NoSecrets(), ZORZO)
    assert problems == []


async def test_the_kinds_and_languages_come_from_the_domain(tmp_path: Path) -> None:
    (tmp_path / "manual.md").write_text(document(kind="manual", lang="es"))
    other = DomainConfig(
        name="other",
        languages={"es": "spanish"},
        language_names={"es": "Spanish"},
        document_kinds=("manual",),
    )
    documents, problems = await check(tmp_path, NoSecrets(), other)
    assert problems == [] and documents[0].meta.kind == "manual" and documents[0].meta.lang == "es"


# -- F04-T09 AC5: a series needs its part and a part its series --------------------------------------------


def test_a_series_and_its_part_are_read() -> None:
    meta, _ = parse("---\n" + VALID + "series: A fixture series\npart: 2\n---\nbody\n")
    assert (meta.series, meta.part) == ("A fixture series", 2)
    assert parse("---\n" + VALID + "---\nbody\n")[0].series is None


@pytest.mark.parametrize(
    ("fields", "missing"),
    [("series: A fixture series\n", "part"), ("part: 1\n", "series")],
    ids=["series without part", "part without series"],
)
def test_a_series_needs_its_part_and_a_part_its_series(fields: str, missing: str) -> None:
    with pytest.raises(FrontMatterError, match=rf"^invalid front matter \({missing}\)$"):
        parse("---\n" + VALID + fields + "---\nbody\n")


@pytest.mark.parametrize("part", ["0", "-1"])
def test_a_part_below_one_is_refused(part: str) -> None:
    with pytest.raises(FrontMatterError, match=r"\(part\)"):
        parse("---\n" + VALID + f"series: A fixture series\npart: {part}\n---\nbody\n")


def test_an_empty_series_name_is_refused() -> None:
    with pytest.raises(FrontMatterError, match=r"\(series\)"):
        parse("---\n" + VALID + "series: ''\npart: 1\n---\nbody\n")


# -- F04-T09 AC4: the corpus stays text --------------------------------------------------------------------


@pytest.mark.parametrize(
    "image",
    ["![The gate](gate.png)", "![The gate][gate]\n\n[gate]: gate.png", '<IMG src="gate.png" alt="The gate">'],
    ids=["inline", "reference", "tag"],
)
async def test_an_image_in_a_documents_text_is_a_finding(tmp_path: Path, image: str) -> None:
    (tmp_path / "doc.md").write_text(document() + "\nText.\n\n" + image + "\n")
    _, [problem] = await check(tmp_path, NoSecrets(), ZORZO)
    assert (problem.file, problem.rule) == ("doc.md", "image in the text (the corpus stays text)")


async def test_a_link_and_a_bang_in_prose_are_no_image(tmp_path: Path) -> None:
    (tmp_path / "doc.md").write_text(document() + "\nWow! [The gate](https://zorzo.dev.br/) and <imgs>.\n")
    _, problems = await check(tmp_path, NoSecrets(), ZORZO)
    assert problems == []
