"""The pinned images of the compose files and the CI workflows, and the bot that proposes
their updates (F05-T27 AC2, AC3)."""

import yaml

from tests.conftest import ROOT
from tests.infra.test_dockerfile import PINNED_IMAGE

COMPOSE_FILES = sorted((ROOT / "infra").glob("compose*.yaml"))
WORKFLOWS = sorted((ROOT / ".github/workflows").glob("*.yml"))
CI_WORKFLOW = ROOT / ".github/workflows/ci.yml"
LOCAL_COMPOSE = ROOT / "infra/compose.yaml"
OUR_IMAGES_PREFIX = "${IMAGE_REPO"
MIN_RELEASE_AGE_DAYS = 14  # AGENTS.md: a pin is a release at least two weeks old


def test_every_image_the_compose_files_run_is_pinned_by_digest() -> None:
    assert COMPOSE_FILES
    for path in COMPOSE_FILES:
        for name, service in yaml.safe_load(path.read_text(encoding="utf-8"))["services"].items():
            image = service.get("image")
            if "build" in service or image is None or image.startswith(OUR_IMAGES_PREFIX):
                continue
            assert PINNED_IMAGE.match(image), f"{path.name} service {name}: {image} is not pinned by digest"


def test_every_image_a_workflow_runs_is_pinned_by_digest() -> None:
    images = []
    for path in WORKFLOWS:
        for job in yaml.safe_load(path.read_text(encoding="utf-8")).get("jobs", {}).values():
            container = job.get("container")
            if container is not None:
                images.append(container if isinstance(container, str) else container["image"])
            images += [service["image"] for service in job.get("services", {}).values()]
    assert images
    for image in images:
        assert PINNED_IMAGE.match(image), f"{image} is not pinned by digest"


def ci_postgres_image() -> str:
    workflow = yaml.safe_load(CI_WORKFLOW.read_text(encoding="utf-8"))
    return str(workflow["jobs"]["check"]["services"]["postgres"]["image"])


def test_ci_runs_the_local_stacks_postgres() -> None:
    local = yaml.safe_load(LOCAL_COMPOSE.read_text(encoding="utf-8"))["services"]["postgres"]["image"]
    assert ci_postgres_image() == local


def test_dependabot_proposes_the_image_updates() -> None:
    config = yaml.safe_load((ROOT / ".github/dependabot.yml").read_text(encoding="utf-8"))
    updates = {update["package-ecosystem"]: update for update in config["updates"]}
    assert set(updates) == {"docker", "docker-compose"}
    for update in updates.values():
        assert update["directory"] == "/infra"
        assert update["cooldown"]["default-days"] >= MIN_RELEASE_AGE_DAYS
    ignored = {(rule["dependency-name"], tuple(rule["update-types"])) for rule in updates["docker"]["ignore"]}
    assert ignored == {("python", ("version-update:semver-minor", "version-update:semver-major"))}
