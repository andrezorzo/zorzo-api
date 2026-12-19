"""The pinned images of the compose files and the CI workflows, and the bot that proposes
their updates (F05-T27 AC2, AC3)."""

from pathlib import Path
from typing import Any

import yaml

from tests.conftest import ROOT
from tests.infra.test_compose import COMPOSE
from tests.infra.test_dockerfile import PINNED_IMAGE

# Both extensions: Docker Compose, GitHub and Dependabot read either.
COMPOSE_FILES = sorted((ROOT / "infra").glob("compose*.y*ml"))
WORKFLOWS = sorted((ROOT / ".github/workflows").glob("*.y*ml"))
DOCKER_ACTION = "docker://"
CI_WORKFLOW = ROOT / ".github/workflows/ci.yml"
OUR_IMAGES_PREFIX = "${IMAGE_REPO"
MIN_RELEASE_AGE_DAYS = 14  # AGENTS.md: a pin is a release at least two weeks old
# The Dockerfile's only registry image is Python's rolling tag; see LLD "Image pins".
PYTHON_DIGEST_COOLDOWN_DAYS = 3


def load_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def test_every_image_the_compose_files_run_is_pinned_by_digest() -> None:
    assert COMPOSE_FILES
    for path in COMPOSE_FILES:
        for name, service in load_yaml(path)["services"].items():
            image = service.get("image")
            if "build" in service or image is None or image.startswith(OUR_IMAGES_PREFIX):
                continue
            assert PINNED_IMAGE.match(image), f"{path.name} service {name}: {image} is not pinned by digest"


def test_every_image_a_workflow_runs_is_pinned_by_digest() -> None:
    images = []
    for path in WORKFLOWS:
        for job in load_yaml(path).get("jobs", {}).values():
            container = job.get("container")
            if container is not None:
                images.append(container if isinstance(container, str) else container["image"])
            images += [service["image"] for service in job.get("services", {}).values()]
            uses = [step.get("uses", "") for step in job.get("steps", [])]
            images += [use.removeprefix(DOCKER_ACTION) for use in uses if use.startswith(DOCKER_ACTION)]
    assert images
    for image in images:
        assert PINNED_IMAGE.match(image), f"{image} is not pinned by digest"


def test_ci_runs_the_local_stacks_postgres() -> None:
    ci = load_yaml(CI_WORKFLOW)["jobs"]["check"]["services"]["postgres"]["image"]
    assert ci == load_yaml(COMPOSE)["services"]["postgres"]["image"]


def test_dependabot_proposes_the_image_updates() -> None:
    config = load_yaml(ROOT / ".github/dependabot.yml")
    updates = {update["package-ecosystem"]: update for update in config["updates"]}
    assert set(updates) == {"docker", "docker-compose"}
    for update in updates.values():
        assert update["directory"] == "/infra"
    assert updates["docker-compose"]["cooldown"]["default-days"] >= MIN_RELEASE_AGE_DAYS
    assert updates["docker"]["cooldown"]["default-days"] == PYTHON_DIGEST_COOLDOWN_DAYS
    assert updates["docker"]["ignore"] == [
        {
            "dependency-name": "python",
            "update-types": ["version-update:semver-minor", "version-update:semver-major"],
        }
    ]
