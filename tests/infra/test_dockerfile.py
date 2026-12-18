"""The images' Dockerfile and their third-party notices (F05-T24 AC1, F05-T25 AC1)."""

import hashlib
import importlib.metadata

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
REQUIRED_STAGES = {API_STAGE, "dashboard", "ingest"}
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
    instructions: list[str] = []
    pending = ""
    for line in stage:
        if not pending and (not line.strip() or line.lstrip().startswith("#")):
            continue
        if line.rstrip().endswith("\\"):
            pending += line.rstrip()[:-1] + " "
            continue
        instructions.append(" ".join((pending + line).split()))
        pending = ""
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
