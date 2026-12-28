# Review nits: F05-T43

From the `simplify` pass (2026-12-27), recorded for a later cleanup task.

- `tests/infra/test_compose_production.py`, `test_only_ollama_has_a_memory_limit_and_it_allows_no_swap`: the
  `if name == "ollama": continue` could be a filtered loop (`for name, service in ... if name != "ollama"`).
- `infra/compose.production.yaml`, the `ollama` service: the two-line comment above `mem_limit` could be one line.
