---
doc_key: understanding-the-code-backend-pt
title: "Entendendo o código, parte 2: ferramentas, ingest, evals e dashboard do zorzo-api"
kind: post
lang: pt
authority: 2
source_url: https://zorzo.dev.br/pt/blog/understanding-the-code-backend/
updated: 2026-12-23
reviewed_by_owner: true
series: Entendendo o código
part: 2
---
# Ferramentas

A etapa de ferramentas deixa o agente chamar ferramentas só de leitura quando a intenção da pergunta as declara. O
núcleo as executa e nunca dá nome a nenhuma.

`ToolRegistry` em `zorzo-api/packages/core/src/rag_core/tools.py:171` guarda as ferramentas que o domínio montou na
inicialização e executa as chamadas de uma requisição:

- confere cada argumento contra os valores que a versão do corpus permite,
- reaproveita o resultado de uma chamada repetida,
- aplica um timeout e repete uma falha passageira com o tenacity.

`run_tool_step` em `zorzo-api/packages/core/src/rag_core/services/tool_loop.py:111` é o laço: cada volta pergunta
ao modelo, pela saída estruturada do gateway, quais ferramentas chamar, e os trechos delas se juntam aos que
assess, answer e verify leem. Uma execução faz no máximo três chamadas de ferramenta.

O laço é nosso, não o `ToolNode` do LangGraph, que devolve ao modelo o erro de uma ferramenta desconhecida e roda
todas as chamadas juntas, sem limite (LLD "1. Code structure", ADR 0006). As ferramentas do domínio,
`search_corpus`, `get_document`, `list_projects` e `contact_options`, ficam em
`zorzo-api/domains/zorzo/src/domain_zorzo/tools/`, e cada intenção lista as que pode chamar.

# Ingest

O ingest transforma a pasta do corpus numa versão nova do corpus. O pipeline fica em
`zorzo-api/packages/core/src/rag_core/ingest/`, conduzido por `run_ingest` em
`zorzo-api/packages/core/src/rag_core/ingest/pipeline.py:64`. Um gate confere a pasta inteira antes de qualquer
embedding:

- front matter válido,
- a revisão do dono,
- nenhuma imagem,
- e nenhum segredo ou dado pessoal, pelo gitleaks e por uma checagem nossa.

Depois cada documento é dividido pelos títulos e pelo tamanho, vira embedding e é gravado como candidato.

> Em produção a ativação tem portão: `activation_refusal` em
> `zorzo-api/packages/core/src/rag_core/ingest/pipeline.py:238` recusa uma versão sem uma execução de evals
> aprovada, feita com a configuração de modelos que vai ao ar e o eval set do repositório.

Então o publisher grava os dados do cérebro e do corpus para o front, cada chunk posicionado por um PCA 3D do
embedding, numa pasta endereçada pelo conteúdo e depois o manifesto (ADRs 0013, 0010, 0020).
`zorzo-api/apps/ingest/` é o comando avulso que liga tudo.

# Evals

O harness de evals fica em `zorzo-api/packages/core/src/rag_core/evals/`. `run_eval` em
`zorzo-api/packages/core/src/rag_core/evals/runner.py:879` passa cada caso dos datasets do domínio pelo mesmo grafo
do agente que a API roda, no próprio processo, contra uma versão do corpus, e calcula as métricas e o veredito por
idioma.

As métricas são Python puro, o juiz é uma chamada nossa com schema por caso e julgamento, e dois wrappers injetam
falhas no roteador de modelos e nas ferramentas. O trace de cada caso é montado em memória, como a API o guardaria,
para conferir a redação de dados e procurar vazamentos.

Por que métricas nossas, e não DeepEval, está no LLD "1. Code structure": ele julga uma afirmação contra todos os
trechos, não os que ela cita, e o import dele carrega arquivos `.env` e envia telemetria.

`zorzo-api/apps/evals/` é o comando de evals, com o probe e a checagem de concordância do juiz, e guarda cada
execução para o portão de ativação e o dashboard. Os posts sobre as evals explicam o eval set, as métricas e as
execuções.

# O dashboard

O dashboard público é um app Django em `zorzo-api/apps/dashboard/`. Ele nunca importa o núcleo: lê o que a API
escreve, no Postgres (ADR 0015). O app data é dono do schema do banco, com os modelos começando em `CorpusVersion`
em `zorzo-api/apps/dashboard/data/models.py:47`, e as migrations dele são o único schema que os outros apps
refletem.

O app pages guarda as views sob /dash/: atividade, traces, evals, defesas e fontes. Os gráficos são SVG escrito
pelos templates, com a geometria calculada em Python, então não precisam de JavaScript e passam numa Content
Security Policy estrita.

Os comandos do app data rodam a retenção e puxam os snapshots externos, cada um disparado por um timer do systemd.
O admin do dono é o do próprio Django, acessível só por um túnel SSH. Os posts sobre o dashboard ensinam a ler cada
página.

# O pacote de domínio

Tudo o que é específico do André fica em `zorzo-api/domains/zorzo/src/domain_zorzo/` (ADR 0011): o corpus, em
Markdown com front matter, o prompt de cada etapa, as intenções de pergunta, as perguntas de exemplo, os datasets
de evals e as ferramentas. `zorzo-api/domains/zorzo/src/domain_zorzo/domain.yaml` declara:

- os idiomas com suas configurações de busca textual do Postgres,
- os tipos de documento,
- as opções de contato,
- os hosts para os quais uma resposta pode linkar
- e os contatos públicos que a checagem de dados pessoais deixa passar.

O núcleo confere tudo na inicialização: uma intenção com um tipo não declarado, um prompt com os slots errados ou
uma ferramenta que o registro não tem impede a API de subir. O domínio implementa o protocolo `Tool` do núcleo e lê
pelas portas que o app entrega, nunca por um adapter.

# Configuração, contratos e infraestrutura

`zorzo-api/config/` guarda a configuração versionada: as cadeias de modelos, os valores de regra em
`zorzo-api/config/limits.yaml` (limites de uso, timeouts, orçamento, retenção) e as metas e o juiz das evals em
`zorzo-api/config/evals.yaml`. Um teste prende cada valor de regra que um documento do corpus afirma ao seu dono
ali.

`zorzo-api/contracts/sse-v1.schema.json` é o schema do stream, gerado a partir dos eventos, e os testes do
zorzo-site conferem os streams gravados contra uma cópia dele, que o gravador de streams atualiza.

`zorzo-api/infra/` guarda o Dockerfile, um target por imagem, o arquivo do compose, as units e timers do systemd
para a retenção, os snapshots, as evals noturnas e a rodada completa semanal, e o Terraform da borda na Cloudflare.

O backend roda numa VPS alcançada só por um Cloudflare Tunnel, e o front fica no Cloudflare Pages, no plano
gratuito (ADRs 0018, 0019, 0020). Os documentos de projeto ficam em `zorzo-api/docs/`; a série "Como este site foi
feito" os percorre.

# Testes

`zorzo-api/tests/` guarda a suíte, rodada com pytest contra um Postgres de verdade e nunca um modelo pago. Os fakes
em `zorzo-api/tests/fakes/` fazem o papel do OpenRouter, do Turnstile, do alerter, do LangSmith e do UptimeRobot:
`FakeOpenRouter` em `zorzo-api/tests/fakes/openrouter.py:86` é um servidor local que o LiteLLM Router chama como se
fosse o provedor, com respostas roteirizadas por modelo.

Os testes cruzam as costuras reais: a rota de ask sobre o provedor fake, os comandos de ingest e de evals como
subprocessos, o dashboard pelo cliente de teste do Django, e cada evento de stream contra o schema commitado. Um
teste de arquitetura roda os contratos de import. Chamadas reais de modelo só acontecem nas execuções de evals.
