"""The chains of the models file, for the active chain panel of `/dash/` (F02-T07; LLD "Dashboard pages").

The file's owner and full validator is the core, which the dashboard never imports (ADR 0015); this reader
takes only `stages.<name>.chain[]` with `provider`, `model` and `paid` (and, on a paid entry, its `price`, for
the estimated cost, F02-T51), checks each, and ignores everything else (base URLs, keys' names, a free entry's
price). It also returns the SHA-256 of the file's bytes, which the page compares with the one the API wrote
with its state.
"""

import hashlib
import math
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Any

import yaml


class ModelsFileError(Exception):
    """The models file can't be read, or a chain in it is malformed."""


@dataclass(frozen=True)
class Price:
    """A paid entry's price, in US$ per million tokens."""

    input_per_mtok: Decimal
    output_per_mtok: Decimal


@dataclass(frozen=True)
class Entry:
    provider: str
    model: str
    paid: bool
    price: Price | None = None  # set on paid entries only


@dataclass(frozen=True)
class StageChain:
    name: str
    entries: list[Entry]


@dataclass(frozen=True)
class Chains:
    stages: list[StageChain]  # in the file's order
    sha256: str


# The last read of each file, by its stat key (path, mtime, size): a render costs one `stat()`, and the file
# is parsed again only when it changes. A failed read is never kept.
_read: dict[Path, tuple[tuple[int, int], Chains]] = {}


def read_chains(path: Path) -> Chains:
    try:
        info = path.stat()
    except OSError as exc:
        raise ModelsFileError(f"cannot read {path}: {type(exc).__name__}") from exc
    key = (info.st_mtime_ns, info.st_size)
    cached = _read.get(path)
    if cached is not None and cached[0] == key:
        return cached[1]
    chains = _parse(path)
    _read[path] = (key, chains)
    return chains


def _parse(path: Path) -> Chains:
    try:
        raw = path.read_bytes()
        content = yaml.safe_load(raw)
    except (OSError, yaml.YAMLError) as exc:
        raise ModelsFileError(f"cannot read {path}: {type(exc).__name__}") from exc
    stages = content.get("stages") if isinstance(content, dict) else None
    if not isinstance(stages, dict):
        raise ModelsFileError(f"{path} has no stages")
    return Chains(
        [StageChain(str(name), _chain(name, stage)) for name, stage in stages.items()],
        hashlib.sha256(raw).hexdigest(),
    )


def _chain(name: str, stage: Any) -> list[Entry]:
    chain = stage.get("chain") if isinstance(stage, dict) else None
    if not isinstance(chain, list):
        raise ModelsFileError(f"stage {name} has no chain list")
    return [_entry(name, item) for item in chain]


def _entry(name: str, item: Any) -> Entry:
    if not isinstance(item, dict):
        raise ModelsFileError(f"stage {name}: a chain entry is not a mapping")
    provider, model, paid = item.get("provider"), item.get("model"), item.get("paid", False)
    if not (isinstance(provider, str) and provider and isinstance(model, str) and model):
        raise ModelsFileError(f"stage {name}: an entry needs a provider and a model")
    if not isinstance(paid, bool):
        raise ModelsFileError(f"stage {name}: paid must be true or false")
    return Entry(provider, model, paid, _price(name, item.get("price")) if paid else None)


def _price(name: str, price: Any) -> Price:
    if not isinstance(price, dict):
        raise ModelsFileError(f"stage {name}: a paid entry needs a price mapping")
    return Price(_per_mtok(name, price, "input_per_mtok"), _per_mtok(name, price, "output_per_mtok"))


def _per_mtok(name: str, price: dict[str, Any], key: str) -> Decimal:
    value = price.get(key)
    if (
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        or value < 0
    ):
        raise ModelsFileError(f"stage {name}: price.{key} must be a finite number, 0 or more")
    return Decimal(repr(value))
