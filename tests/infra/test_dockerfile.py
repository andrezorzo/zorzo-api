"""The API image's Dockerfile (F05-T24 AC1)."""

import hashlib

from rag_core.adapters.prompt_guard import MODEL, MODEL_REVISION

from tests.conftest import ROOT

DOCKERFILE = ROOT / "infra/Dockerfile"
NOTICE = ROOT / "NOTICE"
API_STAGE_LINE = "FROM base AS api"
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


def api_stage_instructions() -> list[str]:
    """The `api` stage's instructions: comments and blank lines dropped, `\\` continuations joined."""
    lines = DOCKERFILE.read_text(encoding="utf-8").splitlines()
    assert API_STAGE_LINE in lines, "the Dockerfile has no api stage"
    rest = lines[lines.index(API_STAGE_LINE) + 1 :]
    stage = []
    for line in rest:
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


def test_the_api_image_copies_the_notice_beside_the_guard_model() -> None:
    instructions = api_stage_instructions()
    assert instructions.count(NOTICE_COPY) == 1
    assert any(i.startswith("ENV ") and GUARD_ENV in i.split() for i in instructions)
    chmod_run = next((n for n, i in enumerate(instructions) if i.startswith("RUN ") and CHMOD in i), None)
    assert chmod_run is not None, "the api stage has no RUN that makes /app/models read-only"
    assert instructions.index(NOTICE_COPY) < chmod_run


def test_the_notice_holds_the_llama_attribution_and_the_license_text() -> None:
    data = NOTICE.read_bytes()
    text = data.decode("utf-8")
    assert ATTRIBUTION in text.splitlines()
    assert text.count(AGREEMENT_TITLE) == 1
    license_bytes = data[data.index(AGREEMENT_TITLE.encode()) :]
    assert hashlib.sha256(license_bytes).hexdigest() == EXPORT_LICENSE_SHA256
    assert MODEL in text
    assert MODEL_REVISION in text
