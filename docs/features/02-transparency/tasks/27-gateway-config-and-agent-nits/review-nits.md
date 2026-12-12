# F02-T27 review nits

Recorded from the simplify and code-review rounds of zorzo-api `bugfix/f02-t27-gateway-config-agent-nits`
(2026-12-12), for a later cleanup task.

| File | Problem | Suggested fix |
| --- | --- | --- |
| `packages/core/src/rag_core/services/verification.py` (`_Text`), `services/conversation.py` (`_Shown`) | Two structural types for "has `.text`" (simplify). | One shared protocol, or type `claims_text` against the claim types it gets. |
| `packages/core/src/rag_core/agent/nodes.py` (`repair_step`) | The `repair` stage and its language retry name the step with a bare `"repair"`, while `route`, `tools` and `answer` use the `services/trace.py` constants (simplify). | A `REPAIR_STEP` beside the others, if a reader of the step by name appears. |
| `packages/core/src/rag_core/models_config.py` (`NVIDIA_KEY_ENV`) | After the one NVIDIA rule, only `tests/evals/test_warm_up.py` reads the constant (simplify). | Move it to the test, or let `ModelSettings.provider_keys` name the variable through it. |
| `packages/core/src/rag_core/services/gateway.py` (`_relay`, `_record`) | "The gateway records calls" is checked in `_relay` (to skip `valid`) and again in `_record` (simplify, altitude). | Let `_record` take the outcome as a callable it calls only when recording. |
| `packages/core/src/rag_core/services/tool_loop.py` (`_tool_calls_schema`), `services/gateway.py` | The cached class's JSON Schema is still built (and its `items` deep-copied) on every tool-loop call (simplify, efficiency). | Cache the generated schema per class too. |
| `packages/core/src/rag_core/services/redact.py` (`scan`) | `_merged` runs once for the labels and again inside `_replace` (simplify, efficiency). | Merge once and pass the merged spans on. |
