"""The images' Dockerfile and their third-party notices (F05-T24 AC1, F05-T25 AC1, F05-T26 AC1)."""

import hashlib
import importlib.metadata
import re

from rag_core.adapters.local_reranker import MODEL as RERANK_MODEL
from rag_core.adapters.local_reranker import MODEL_REVISION as RERANK_REVISION
from rag_core.adapters.prompt_guard import MODEL, MODEL_REVISION

from tests.conftest import ROOT

DOCKERFILE = ROOT / "infra/Dockerfile"
NOTICE = ROOT / "NOTICE"
BASE_STAGE = "base"
API_STAGE = "api"
BASE_NOTICE_COPY = "COPY --chmod=444 NOTICE /app/NOTICE"
APACHE_LICENSE = ROOT / "LICENSES/Apache-2.0.txt"
RERANK_LICENSE_COPY = "COPY LICENSES/Apache-2.0.txt /app/models/rerank/LICENSE"
RERANK_ENV = "RERANK_CACHE_DIR=/app/models/rerank"
# https://www.apache.org/licenses/LICENSE-2.0.txt, read 2026-12-18.
APACHE_LICENSE_SHA256 = "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"
FASTTEXT_CREDITS = (
    "lid.176.ftz",
    "Facebook AI Research",
    "CC BY-SA 3.0",
    "https://creativecommons.org/licenses/by-sa/3.0/",
    "https://fasttext.cc/docs/en/language-identification.html",
)
INGEST_STAGE = "ingest"
REQUIRED_STAGES = {API_STAGE, "dashboard", INGEST_STAGE, "backup"}
NOTICE_COPY = "COPY NOTICE /app/models/guard/NOTICE"
GUARD_ENV = "GUARD_CACHE_DIR=/app/models/guard"
CHMOD = "chmod -R a-w,a+rX /app/models"
ATTRIBUTION = (
    "Llama 4 is licensed under the Llama 4 Community License, "
    "Copyright © Meta Platforms, Inc. All Rights Reserved."
)
AGREEMENT_TITLE = "LLAMA 4 COMMUNITY LICENSE AGREEMENT"
# The export's LICENSE at the pinned revision, read 2026-12-18.
EXPORT_LICENSE_SHA256 = "90ae4807183070953bd8da5d7be81c4494920fb54c74359383c8a4536bf003c3"
UV_MOUNT_PREFIX = "RUN --mount=from=ghcr.io/astral-sh/uv:"
UV_MOUNT_SUFFIX = ",source=/uv,target=/usr/local/bin/uv"
UV_SYNC = "uv sync --frozen --no-dev"
GITLEAKS_TARBALL = "gitleaks_${GITLEAKS_VERSION}_linux_x64.tar.gz"
GITLEAKS_LICENSE_DIR = "/usr/local/share/doc/gitleaks"
GITLEAKS_LICENSE = f"{GITLEAKS_LICENSE_DIR}/LICENSE"
# In the order the one download `RUN` must run them (F05-T26 decision 6).
GITLEAKS_RUN_STEPS = (
    "sha256sum -c",
    f"tar -xzf {GITLEAKS_TARBALL} --no-same-owner -C /usr/local/bin gitleaks",
    f"tar -xzf {GITLEAKS_TARBALL} --no-same-owner -C {GITLEAKS_LICENSE_DIR} LICENSE",
    f"chmod 444 {GITLEAKS_LICENSE}",
    "rm -f gitleaks_*",
)
GITLEAKS_CREDITS = (
    "Copyright (c) 2019 Zachary Rice",
    "MIT License",
    "https://github.com/gitleaks/gitleaks",
    GITLEAKS_LICENSE,
)
COPY_FROM = "COPY --from="
# `<image>:<tag>@sha256:<index digest>`: the tag says what the pin follows, the digest fixes the bytes.
PINNED_IMAGE = re.compile(r"^[^@\s]+:[\w][\w.-]{0,127}@sha256:[0-9a-f]{64}$")
MOUNT_OPTION = "--mount="
COPY_FROM_OPTION = "--from="
# A heredoc opener (`<<EOF`, `<<-"END-SCRIPT"`) at the start of a word in RUN, COPY or ADD: its body lines are
# not instructions.
HEREDOC = re.compile(r"(?:^|\s)<<-?([\"']?)([^\s<\"']+)\1")
HEREDOC_INSTRUCTIONS = ("RUN", "COPY", "ADD")
STAGE_NAME_TOKENS = 3  # `<image> AS <name>`


def dockerfile_lines() -> list[str]:
    return DOCKERFILE.read_text(encoding="utf-8").splitlines()


def stage_instructions(name: str) -> list[str]:
    """A stage's instructions: comments and blank lines dropped, `\\` continuations joined."""
    lines = dockerfile_lines()
    start = next(
        (n for n, line in enumerate(lines) if line.startswith("FROM ") and line.split()[-2:] == ["AS", name]),
        None,
    )
    assert start is not None, f"the Dockerfile has no {name} stage"
    stage = []
    for line in lines[start + 1 :]:
        if line.startswith("FROM "):
            break
        stage.append(line)
    return joined_instructions(stage)


def joined_instructions(lines: list[str]) -> list[str]:
    """Instructions as BuildKit reads them: comment and blank lines dropped (also inside a continuation),
    `\\` continuations joined, heredoc bodies skipped, whitespace runs read as one space."""
    instructions: list[str] = []
    pending = ""
    heredoc_end = None
    for line in lines:
        if heredoc_end is not None:
            if line.strip() == heredoc_end:
                heredoc_end = None
            continue
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line.rstrip().endswith("\\"):
            pending += line.rstrip()[:-1] + " "
            continue
        instruction = " ".join((pending + line).split())
        instructions.append(instruction)
        pending = ""
        heredoc = (
            HEREDOC.search(instruction) if instruction.split()[0].upper() in HEREDOC_INSTRUCTIONS else None
        )
        heredoc_end = heredoc.group(2) if heredoc else None
    # Fail closed: a heredoc read wrong would otherwise hide every instruction after it.
    assert heredoc_end is None, f"heredoc {heredoc_end} never closes"
    if pending.strip():
        instructions.append(" ".join(pending.split()))
    return instructions


def assert_copied_before_the_chmod(instructions: list[str], copy: str, env: str) -> None:
    """`copy` appears once, an `ENV` sets `env` (its folder), and it precedes the read-only `chmod`."""
    assert instructions.count(copy) == 1
    assert any(i.startswith("ENV ") and env in i.split() for i in instructions)
    chmod_run = next((n for n, i in enumerate(instructions) if i.startswith("RUN ") and CHMOD in i), None)
    assert chmod_run is not None, "the api stage has no RUN that makes /app/models read-only"
    assert instructions.index(copy) < chmod_run


def test_every_image_carries_the_notice() -> None:
    assert stage_instructions(BASE_STAGE).count(BASE_NOTICE_COPY) == 1
    later = [
        line for line in dockerfile_lines() if line.startswith("FROM ") and line.split()[-1] != BASE_STAGE
    ]
    assert all(line.startswith("FROM base AS ") for line in later), later
    assert {line.split()[-1] for line in later} >= REQUIRED_STAGES


def test_the_api_image_copies_the_apache_license_beside_the_rerank_model() -> None:
    assert_copied_before_the_chmod(stage_instructions(API_STAGE), RERANK_LICENSE_COPY, RERANK_ENV)


def test_the_apache_license_is_the_canonical_text() -> None:
    assert hashlib.sha256(APACHE_LICENSE.read_bytes()).hexdigest() == APACHE_LICENSE_SHA256


def test_the_api_image_copies_the_notice_beside_the_guard_model() -> None:
    assert_copied_before_the_chmod(stage_instructions(API_STAGE), NOTICE_COPY, GUARD_ENV)


def test_the_notice_holds_the_llama_attribution_and_the_license_text() -> None:
    data = NOTICE.read_bytes()
    text = data.decode("utf-8")
    assert ATTRIBUTION in text.splitlines()
    assert text.count(AGREEMENT_TITLE) == 1
    license_bytes = data[data.index(AGREEMENT_TITLE.encode()) :]
    assert hashlib.sha256(license_bytes).hexdigest() == EXPORT_LICENSE_SHA256
    assert MODEL in text
    assert MODEL_REVISION in text


def assert_in_notice(*phrases: str) -> None:
    """Each phrase is in NOTICE, whitespace runs read as one space so a wrapped line doesn't matter."""
    text = " ".join(NOTICE.read_text(encoding="utf-8").split())
    for phrase in phrases:
        assert phrase in text, phrase


def test_the_notice_credits_the_rerank_model() -> None:
    assert_in_notice(
        RERANK_MODEL,
        RERANK_REVISION,
        "Apache License, Version 2.0",
        "LICENSES/Apache-2.0.txt",
        "/app/models/rerank/LICENSE",
    )


def test_the_notice_credits_fasttext() -> None:
    assert_in_notice(*FASTTEXT_CREDITS, f"fast-langdetect {importlib.metadata.version('fast-langdetect')}")


def stage_names() -> list[str]:
    """The names of the `FROM … AS <name>` stages, in file order."""
    return [line.split()[-1] for line in dockerfile_lines() if line.startswith("FROM ") and " AS " in line]


def test_no_stage_copies_from_another_image() -> None:
    names = stage_names()
    for position, name in enumerate(names):
        earlier = names[:position]
        for instruction in stage_instructions(name):
            if instruction.startswith(COPY_FROM):
                source = instruction.removeprefix(COPY_FROM).split()[0]
                assert source in earlier, f"{name} copies from {source}, not an earlier stage"


def test_uv_is_mounted_only_to_sync() -> None:
    syncs = [i for i in stage_instructions(BASE_STAGE) if UV_SYNC in i]
    assert len(syncs) == 1
    assert syncs[0].startswith(UV_MOUNT_PREFIX)
    assert syncs[0].split()[1].endswith(UV_MOUNT_SUFFIX)


def test_the_ingest_image_carries_the_gitleaks_license() -> None:
    runs = [i for i in stage_instructions(INGEST_STAGE) if i.startswith("RUN ") and "sha256sum -c" in i]
    assert len(runs) == 1
    position = 0
    for step in GITLEAKS_RUN_STEPS:
        assert runs[0].count(step) == 1, step
        found = runs[0].index(step)
        assert found >= position, f"{step} is out of order"
        position = found


def dockerfile_arg(name: str) -> str:
    """The value of an `ARG <name>=<value>` line, the form `ci.yml`'s `sed` reads."""
    prefix = f"ARG {name}="
    values = [line.removeprefix(prefix) for line in dockerfile_lines() if line.startswith(prefix)]
    assert len(values) == 1, f"expected one {prefix} line"
    return values[0]


def test_the_notice_credits_gitleaks() -> None:
    assert_in_notice(f"gitleaks {dockerfile_arg('GITLEAKS_VERSION')}", *GITLEAKS_CREDITS)


def dockerfile_image_references() -> list[str]:
    """Every image a `FROM`, `COPY … --from=` or `--mount=…from=` takes, in every stage, named or not,
    minus the earlier stages (by name or index). Docker reads instructions and `AS` in any case, so this
    does too."""
    references: list[str] = []
    earlier: list[str] = []
    for instruction in joined_instructions(dockerfile_lines()):
        keyword, *tokens = instruction.split()
        keyword = keyword.upper()
        sources = []
        if keyword == "FROM":
            sources.append(next(token for token in tokens if not token.startswith("--")))
        for token in tokens:
            if keyword == "COPY" and token.startswith(COPY_FROM_OPTION):
                sources.append(token.removeprefix(COPY_FROM_OPTION))
            if token.startswith(MOUNT_OPTION):
                pairs = [pair.partition("=") for pair in token.removeprefix(MOUNT_OPTION).split(",")]
                sources += [value for key, _, value in pairs if key.lower() == "from"]
        references += [source for source in sources if source.lower() not in earlier and not source.isdigit()]
        if keyword == "FROM" and len(tokens) >= STAGE_NAME_TOKENS and tokens[-2].upper() == "AS":
            earlier.append(tokens[-1].lower())
    return references


def test_every_image_the_dockerfile_takes_is_pinned_by_digest() -> None:
    references = dockerfile_image_references()
    assert any(reference.startswith("python:") for reference in references)
    assert any(reference.startswith("ghcr.io/astral-sh/uv:") for reference in references)
    for reference in references:
        assert PINNED_IMAGE.match(reference), f"{reference} is not <image>:<tag>@sha256:<digest>"
