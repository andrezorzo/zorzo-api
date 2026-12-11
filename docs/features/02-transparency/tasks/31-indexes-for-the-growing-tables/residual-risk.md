# Residual risk (F02-T31)

| Risk | Why it is accepted | What would show it |
| --- | --- | --- |
| `tests/schema/test_migrations.py`'s reversibility test runs `migrate data 0013` and a plain `migrate`, so a later `data` migration is reversed and reapplied inside it, and an irreversible one breaks the test (T32-02). | The newest `data` migration is `0014_growing_table_indexes.py`, and the plan fixed the test's steps. | A `0015` `data` migration being planned: pin the test to `0014` then. (F02-T32) |
