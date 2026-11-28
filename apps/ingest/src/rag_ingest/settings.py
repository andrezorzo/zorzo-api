"""Ingest settings, validated at startup (LLD "Configuration")."""

from pathlib import Path

from rag_core.settings import AppSettings


class IngestSettings(AppSettings):
    data_dir: Path = Path("var/data")
    gitleaks_binary: str = "gitleaks"
    # The eval config, for `JUDGE_AGREEMENT_MIN` at activation (LLD "6.1 Corpus version").
    evals_file: Path = Path("config/evals.yaml")
