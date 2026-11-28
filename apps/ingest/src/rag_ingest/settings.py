"""Ingest settings, validated at startup (LLD "Configuration")."""

from pathlib import Path

from rag_core.settings import ModelsFileSettings


class IngestSettings(ModelsFileSettings):
    # The models file (`MODELS_FILE`) is the API's: a gated activation compares its version with the run's.
    data_dir: Path = Path("var/data")
    gitleaks_binary: str = "gitleaks"
    # The eval config, for `JUDGE_AGREEMENT_MIN` at activation (LLD "6.1 Corpus version").
    evals_file: Path = Path("config/evals.yaml")
