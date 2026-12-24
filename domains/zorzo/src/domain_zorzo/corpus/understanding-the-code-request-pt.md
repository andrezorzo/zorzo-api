---
doc_key: understanding-the-code-request-pt
title: "Entendendo o código, parte 1: o zorzo-api e o caminho de uma pergunta"
kind: post
lang: pt
authority: 2
source_url: https://zorzo.dev.br/pt/blog/understanding-the-code-request/
updated: 2026-12-10
reviewed_by_owner: true
series: Entendendo o código
part: 1
---
# Dois repositórios, um workspace

O código do site está em dois repositórios públicos no GitHub, com licença MIT (ADR 0010): o zorzo-api guarda o
backend, a infraestrutura e os documentos de projeto, e o zorzo-site o front estático. Esta parte segue uma
pergunta pelo zorzo-api; a parte 2 cobre as ferramentas, o ingest, as evals, o dashboard e o resto, e a parte 3
cobre o zorzo-site.

O zorzo-api é um workspace uv, com os membros listados em `zorzo-api/pyproject.toml:22`: o núcleo genérico (o
pacote `rag_core`), quatro apps construídos em três imagens e o pacote de domínio (ADR 0012).

No núcleo, os serviços guardam as regras e só falam com o mundo por portas, e só os adapters abrem conexões. O
núcleo nunca importa o app da API, do ingest ou das evals, nem um domínio, o domínio nunca importa um adapter, e o
dashboard nunca importa o núcleo: contratos de import em `zorzo-api/pyproject.toml` garantem isso na CI.

A configuração `DOMAIN` escolhe o pacote de domínio, carregado na inicialização por `load_domain` em
`zorzo-api/packages/core/src/rag_core/domain.py:84`, então outro domínio é outra pasta, não uma mudança no núcleo
(ADR 0011).

# O app da API

A API é um app FastAPI em `zorzo-api/apps/api/`. `create_app` em `zorzo-api/apps/api/src/rag_api/main.py:204`
valida as configurações, carrega o domínio e liga os adapters aos serviços do núcleo, então uma configuração errada
para tudo antes de servir.

`POST /api/v1/ask` é `ask` em `zorzo-api/apps/api/src/rag_api/ask.py:133`. Ele roda o gate primeiro, então uma
recusa é um erro HTTP simples, e só depois abre o stream: Server-Sent Events pelo sse-starlette, que traz o
heartbeat, a desconexão e o enquadramento (ADR 0005).

Cada etapa é um evento, um modelo Pydantic por tipo. Esses modelos são a fonte do JSON Schema do stream em
`zorzo-api/contracts/`: `sse_schema` em `zorzo-api/packages/core/src/rag_core/events.py:267` gera o schema, e um
teste falha quando o arquivo commitado se afasta dele. Um fan-out manda cada evento para o stream, para o trace
guardado e para o LangSmith.

# O grafo do agente

O agente é uma máquina de estados LangGraph limitada em `zorzo-api/packages/core/src/rag_core/agent/` (ADR 0006):
etapas fixas, arestas fixas e um limite em cada laço, nunca um laço em que o modelo escolhe a próxima etapa.

`build_graph` em `zorzo-api/packages/core/src/rag_core/agent/graph.py:99` liga as etapas: guard, route, cache,
retrieve, a etapa de ferramentas quando a intenção as declara, assess, um reformulate opcional, answer, verify e um
repair opcional, com saídas para abstenção, recusa, contato e resposta só de busca.

Cada etapa é uma função que chama os serviços, que chegam a ela pelo contexto de runtime do LangGraph, e devolve só
o estado que muda.

> Uma falha de modelo nunca levanta exceção: a execução fica degradada e termina com resposta só de busca.

Só a conversa sobrevive à execução: `checkpointer` em `zorzo-api/packages/core/src/rag_core/agent/memory.py:13` a
guarda no Postgres pelo id da sessão, com um serializador limitado a tipos simples (ADR 0001). Só o
`rag_core.agent` importa o LangGraph.

# Retrieval

`retrieve` em `zorzo-api/packages/core/src/rag_core/services/retrieval.py:114` calcula o embedding da pergunta,
busca numa versão do corpus e reordena os resultados. A busca é híbrida numa só consulta SQL, a similaridade do
pgvector e a busca textual do Postgres em cada idioma fundidas por reciprocal rank fusion, em `search` em
`zorzo-api/packages/core/src/rag_core/adapters/pgvector_store.py:158`.

O corpus fica no mesmo Postgres de todo o resto (ADR 0001), em tabelas nossas e não no vector store do LangChain,
então cada chunk carrega a versão do corpus e ativar uma versão é atômico (ADR 0013). Os embeddings vêm do bge-m3
no Ollama, na mesma máquina (ADR 0008). O rerank é uma cadeia (ADR 0022):

1. um reranker pago pelo model gateway, dentro do orçamento diário,
2. depois um cross-encoder local em ONNX,
3. depois a ordem fundida, então um nível que falha nunca derruba a pergunta.

# O model gateway

Toda chamada de modelo passa por `ModelGateway` em `zorzo-api/packages/core/src/rag_core/services/gateway.py:237`.
Cada estágio (route, rerank, answer, judge) tem uma cadeia em `zorzo-api/config/models.yaml`.

O gateway a percorre: cada entrada gratuita fora de cooldown, depois a entrada paga se a estimativa couber no que
sobra do orçamento do dia e da requisição, reservada no Postgres antes da chamada e acertada depois. Toda chamada
roda dentro do prazo da requisição, e uma cadeia esgotada levanta exceção, que o grafo transforma em resposta só de
busca.

As chamadas passam por um LiteLLM Router, em `LiteLLMModels` em
`zorzo-api/packages/core/src/rag_core/adapters/litellm_models.py:79`: um grupo de modelo por entrada, timeouts e
cooldowns do LiteLLM, e nenhum retry ou fallback dele, porque o gateway percorre a cadeia (ADR 0016). Quais
provedores podem servir produção depende dos termos de cada um (ADR 0017, que substitui o ADR 0007).

# Verification e o answer cache

O modelo de resposta escreve um contrato: afirmações, cada uma citando trechos por número. `cite` em
`zorzo-api/packages/core/src/rag_core/services/verification.py:137` mapeia os números para ids de chunk, ou para a
fonte de uma ferramenta, e descarta a afirmação que não cita nada ou cita um trecho que a requisição nunca teve.

Um modelo juiz então rotula cada afirmação contra os trechos que ela cita, e só esses. Uma afirmação sem apoio é
removida, assim como uma com link fora dos hosts permitidos, e um canary escondido no prompt bloqueia a resposta
que o vaza; uma etapa de repair pode reescrever uma resposta que falhou.

`AnswerCacheService` em `zorzo-api/packages/core/src/rag_core/services/answer_cache.py:47` reaproveita as
afirmações verificadas de uma pergunta anterior parecida o bastante: uma busca de vizinho mais próximo no Postgres
filtrada por idioma, versão do corpus e configuração de modelos numa só consulta (ADR 0014), então dados novos
nunca reaproveitam uma resposta velha. Uma falha do cache é um miss, nunca uma pergunta que falha.

# Gate e guard

`Gate` em `zorzo-api/packages/core/src/rag_core/services/gate.py:35` é o que a pergunta precisa passar antes de o
stream abrir:

- a checagem de bot do Turnstile, que falha fechada,
- a normalização e o limite de tamanho,
- e os limites de uso, guardados no Postgres.

O orçamento diário não é uma recusa: depois do gate a route pergunta o modo do gateway, e um orçamento gasto
responde só com busca.

O guard defende o agente em camadas. A primeira, `check_input` em
`zorzo-api/packages/core/src/rag_core/services/guard.py:73`, dá uma nota à pergunta com o Llama Prompt Guard 2,
rodado localmente por `zorzo-api/packages/core/src/rag_core/adapters/prompt_guard.py`, então um ataque bloqueado
não custa chamada de modelo.

Os trechos entram no prompt marcados como não confiáveis, as ferramentas só leem, e a verification confere a saída.
Cada bloqueio vira uma linha do log de defesas, escrita em segundo plano sem a pergunta, que a página de defesas
lê.
