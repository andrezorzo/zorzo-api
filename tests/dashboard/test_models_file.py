"""F02-T07 AC3: the dashboard's reader of the models file (`rag_dashboard/models_file.py`), for the active
chain panel.

It takes only each stage's chain (provider, model, paid) and the SHA-256 of the file's bytes; the core's
validator is the file's owner (ADR 0015).
"""

import hashlib
from decimal import Decimal
from pathlib import Path

import pytest
from rag_dashboard.models_file import Entry, ModelsFileError, Price, StageChain, read_chains

from tests.dashboard.conftest import run_dashboard

ROOT = Path(__file__).resolve().parents[2]
TEST_MODELS = ROOT / "tests/fixtures/models.test.yaml"

MODELS = """
providers:
  groq: {base_url: "https://api.groq.com/openai/v1", key_env: GROQ_API_KEY}
stages:
  route:
    max_tokens: 100
    chain:
      - {provider: groq, model: llama-3.1-8b-instant}
  rerank:
    max_tokens: 1
    chain: []
  answer:
    max_tokens: 900
    chain:
      - {provider: groq, model: llama-3.3-70b}
      - {provider: openrouter, model: "openai/gpt-4o-mini", paid: true,
         price: {input_per_mtok: 0.15, output_per_mtok: 0.6}}
"""


def test_the_reader_takes_only_the_chains_in_the_files_order(tmp_path: Path) -> None:
    path = tmp_path / "models.yaml"
    path.write_text(MODELS)
    chains = read_chains(path)
    assert chains.stages == [
        StageChain("route", [Entry("groq", "llama-3.1-8b-instant", paid=False)]),
        StageChain("rerank", []),
        StageChain(
            "answer",
            [
                Entry("groq", "llama-3.3-70b", paid=False),
                Entry(
                    "openrouter",
                    "openai/gpt-4o-mini",
                    paid=True,
                    price=Price(Decimal("0.15"), Decimal("0.6")),
                ),
            ],
        ),
    ]
    assert chains.sha256 == hashlib.sha256(MODELS.encode()).hexdigest()


def test_the_hash_is_of_the_files_bytes() -> None:
    assert read_chains(TEST_MODELS).sha256 == hashlib.sha256(TEST_MODELS.read_bytes()).hexdigest()


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("stages: [", id="not YAML"),
        pytest.param("- a list", id="not a mapping"),
        pytest.param("providers: {}", id="no stages"),
        pytest.param("stages: {answer: {chain: {provider: groq}}}", id="chain not a list"),
        pytest.param("stages: {answer: {chain: [{provider: groq}]}}", id="no model"),
        pytest.param("stages: {answer: {chain: [{provider: '', model: m}]}}", id="empty provider"),
        pytest.param("stages: {answer: {chain: [{provider: groq, model: 7}]}}", id="model not a string"),
        pytest.param(
            "stages: {answer: {chain: [{provider: groq, model: m, paid: 'yes'}]}}", id="paid not a bool"
        ),
        pytest.param(
            "stages: {answer: {chain: [{provider: p, model: m, paid: true}]}}", id="paid without a price"
        ),
        pytest.param(
            "stages: {answer: {chain: [{provider: p, model: m, paid: true, price: 3}]}}",
            id="price not a mapping",
        ),
        pytest.param(
            "stages: {answer: {chain: [{provider: p, model: m, paid: true, price: {input_per_mtok: 1}}]}}",
            id="price missing a key",
        ),
        pytest.param(
            "stages: {answer: {chain: [{provider: p, model: m, paid: true,"
            " price: {input_per_mtok: true, output_per_mtok: 1}}]}}",
            id="price a bool",
        ),
        pytest.param(
            "stages: {answer: {chain: [{provider: p, model: m, paid: true,"
            " price: {input_per_mtok: -1, output_per_mtok: 1}}]}}",
            id="price negative",
        ),
        pytest.param(
            "stages: {answer: {chain: [{provider: p, model: m, paid: true,"
            " price: {input_per_mtok: .inf, output_per_mtok: 1}}]}}",
            id="price not finite",
        ),
        pytest.param(
            "stages: {answer: {chain: [{provider: p, model: m, paid: true,"
            " price: {input_per_mtok: '1', output_per_mtok: 1}}]}}",
            id="price a string",
        ),
    ],
)
def test_the_reader_refuses_a_malformed_file(tmp_path: Path, text: str) -> None:
    path = tmp_path / "models.yaml"
    path.write_text(text)
    with pytest.raises(ModelsFileError):
        read_chains(path)


def test_a_free_entrys_price_is_not_read(tmp_path: Path) -> None:
    path = tmp_path / "models.yaml"
    path.write_text(
        "stages: {sort: {chain: [{provider: p, model: m, price: {input_per_mtok: 1, output_per_mtok: 1}}]}}"
    )
    assert read_chains(path).stages[0].entries == [Entry("p", "m", paid=False)]


def test_the_reader_refuses_a_missing_file(tmp_path: Path) -> None:
    with pytest.raises(ModelsFileError):
        read_chains(tmp_path / "missing.yaml")


def test_a_changed_file_is_read_again(tmp_path: Path) -> None:
    path = tmp_path / "models.yaml"
    path.write_text(MODELS)
    assert [stage.name for stage in read_chains(path).stages] == ["route", "rerank", "answer"]
    changed = MODELS.replace("  rerank:\n    max_tokens: 1\n    chain: []\n", "")
    path.write_text(changed)  # another size: a new read even within the same mtime tick
    chains = read_chains(path)
    assert [stage.name for stage in chains.stages] == ["route", "answer"]
    assert chains.sha256 == hashlib.sha256(changed.encode()).hexdigest()


def models_file_setting(env: dict[str, str]) -> Path:
    """`MODELS_FILE` as the dashboard reads it, from `apps/dashboard` (gunicorn's `--chdir` in the image)."""
    result = run_dashboard(
        ["-c", "from rag_dashboard import settings; print(settings.MODELS_FILE)"],
        "postgresql://x@localhost/y",
        ROOT / "apps/dashboard",
        {"MODELS_FILE": None, **env},
    )
    result.check_returncode()
    return Path(result.stdout.strip())


@pytest.mark.parametrize(
    ("env", "expected"),
    [
        pytest.param({}, ROOT / "config/models.local.yaml", id="unset"),
        pytest.param({"MODELS_FILE": ""}, ROOT / "config/models.local.yaml", id="blank"),
        pytest.param(
            {"APP_ENV": "production", "DJANGO_SECRET_KEY": "k"}, ROOT / "config/models.yaml", id="prod"
        ),
        pytest.param({"MODELS_FILE": "config/models.yaml"}, ROOT / "config/models.yaml", id="relative"),
        pytest.param({"MODELS_FILE": "/etc/models.yaml"}, Path("/etc/models.yaml"), id="absolute"),
    ],
)
def test_the_models_file_is_the_one_the_api_reads_whatever_the_working_directory(
    env: dict[str, str], expected: Path
) -> None:
    # The API runs from the repository root (`/app` in the image): a relative path is read from there.
    assert models_file_setting(env) == expected
