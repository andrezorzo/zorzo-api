# F05-T12: owner's visual check

The check AC1 asks for (`plan.md`, AC1): the 20 post heroes side by side, from the site built from the branch
(`npm run build` with `ZORZO_API_DIR` at the zorzo-api branch, served by `tools/serve.py`), with the subtitles, the
covers' alt text, and the figures' alt text and captions in both languages.

- `contact-sheet-en.jpg`: the 20 heroes at 1440 × 900, English.
- `contact-sheet-pt.jpg`: the 20 heroes at 390 × 844, Portuguese.
- `cover-reference.jpg`: the reference the covers follow.
- The alt text and captions are in each post's figures file: `src/content/figures/<base>/figures.yaml` in zorzo-site
  (the round's in `src/content/rounds/2026-12-07-free-models-round-1/figures.yaml`).

## Covers as a series

2026-12-16: the owner looked at the 20 covers side by side (a contact sheet of the imported `cover.webp` files) and
approved them as a series ("parece ok pra mim").

## Per post

2026-12-16: the owner checked the heroes, subtitles, alt text and captions on the site built from the branch
(served on port 4180) and approved every post ("tudo ok na conferência visual").

| Post | Subtitle (en) | Subtitle (pt) | Verdict |
| --- | --- | --- | --- |
| `dashboard-defenses` | The defenses page: what the agent's defense layers blocked on the live site, and how it did on the attacks of its tests. | A página de defesas: o que as camadas de defesa do agente bloquearam no site no ar, e como ele foi nos ataques dos testes. | ok (2026-12-16) |
| `dashboard-overview-activity` | The overview's activity figures: how much the agent is asked, how fast it answers and how often it succeeds. | Os números de atividade da visão geral: quanto o agente recebe de perguntas, com que rapidez responde e com que frequência acerta. | ok (2026-12-16) |
| `dashboard-overview-status` | The overview's right column: whether the agent can answer right now, with which models, and what it is spending. | A coluna da direita da visão geral: se o agente consegue responder agora, com quais modelos, e quanto está gastando. | ok (2026-12-16) |
| `dashboard-trace-and-sources` | Every question leaves a trace, the record of how its answer was made, and this is how to read one. | Toda pergunta deixa um trace, o registro de como a resposta foi feita, e é assim que se lê um. | ok (2026-12-16) |
| `evals-layers-and-metrics` | Every metric belongs to one of three layers, so a drop shows where it comes from, and each is measured per language. | Toda métrica pertence a uma de três camadas, para que uma queda mostre de onde vem, e cada uma é medida por língua. | ok (2026-12-16) |
| `evals-model-rounds` | The order of each step's free models decides who answers most visitors, so a model round measures it instead of guessing. | A ordem dos modelos gratuitos de cada etapa decide quem responde à maioria dos visitantes, então uma rodada de modelos a mede em vez de chutar. | ok (2026-12-16) |
| `evals-pre-release-and-nightly-runs` | Two kinds of run: one before a version goes live, which decides its activation, and one every night on the live site, which can alert André. | Dois tipos de rodada: uma antes de uma versão ir ao ar, que decide a ativação, e uma toda noite no site no ar, que pode alertar André. | ok (2026-12-16) |
| `evals-reading-the-evals-page` | How to read the evals page: the current run, its metrics, the live results, the trend and the failures. | Como ler a página de evals: a rodada atual, as métricas, os resultados ao vivo, a tendência e as falhas. | ok (2026-12-16) |
| `evals-the-activation-gate` | How a new corpus version goes from André's documents to the live site, and the one check it must pass to get there. | Como uma versão nova do corpus vai dos documentos de André ao site no ar, e a única checagem que precisa passar para chegar lá. | ok (2026-12-16) |
| `evals-the-eval-judge` | The eval judge scores the eval runs: one pinned model, checked against André's own labels, and never changed together with the models. | O juiz das evals pontua as rodadas de avaliação: um modelo fixo, conferido com os rótulos do próprio André, e nunca trocado junto com os modelos. | ok (2026-12-16) |
| `evals-the-eval-set` | No change reaches visitors without a measured comparison: what the evals measure, and the questions they ask. | Nenhuma mudança chega aos visitantes sem uma comparação medida: o que as evals medem, e as perguntas que fazem. | ok (2026-12-16) |
| `how-the-site-works` | An AI agent answers questions about André's work from documents he reviewed, citing a source for every claim. | Um agente de IA responde perguntas sobre o trabalho do André a partir de documentos que ele revisou, citando uma fonte para cada afirmação. | ok (2026-12-16) |
| `how-this-was-built-code-to-merge` | A task from its plan commit to merged code: tests first, a review loop that ends only on a clean round, and a merge by risk tier. | Uma tarefa do plan commit ao código integrado: testes primeiro, um ciclo de revisão que só acaba numa rodada limpa, e um merge por faixa de risco. | ok (2026-12-16) |
| `how-this-was-built-idea-to-spec` | How AI coding agents build the site along one path, and the documents that come before any feature. | Como agentes de código com IA constroem o site por um caminho só, e os documentos que vêm antes de qualquer funcionalidade. | ok (2026-12-16) |
| `how-this-was-built-tasks-and-plans` | From a feature's spec to tasks cut as tracer bullets, planned in waves, each with a plan André approves before any code. | Da spec de uma funcionalidade a tarefas cortadas como tracer bullets, planejadas em ondas, cada uma com um plano que o André aprova antes do código. | ok (2026-12-16) |
| `reading-the-dashboard` | The site's public dashboard: its five pages, what each one shows, and where every figure on them comes from. | O painel público do site: suas cinco páginas, o que cada uma mostra e de onde vem cada número nelas. | ok (2026-12-16) |
| `understanding-the-code-backend` | The rest of zorzo-api: the tool loop, the ingest, the evals, the dashboard, the domain package and the tests. | O resto do zorzo-api: o laço de ferramentas, o ingest, os evals, o dashboard, o pacote de domínio e os testes. | ok (2026-12-16) |
| `understanding-the-code-request` | A question's path through zorzo-api: the workspace, the API, the agent graph, retrieval, the model gateway and the checks. | O caminho de uma pergunta pelo zorzo-api: o workspace, a API, o grafo do agente, a retrieval, o model gateway e as checagens. | ok (2026-12-16) |
| `understanding-the-code-site` | zorzo-site, the front: a static Astro build, the blog, the 3D brain, the interface and the edge. | O zorzo-site, a frente: um build estático do Astro, o blog, o cérebro 3D, a interface e a borda. | ok (2026-12-16) |
| `2026-12-07-free-models-round-1` | Nine free models, three steps, one round: how each chain's order was measured, and the order chosen. | Nove modelos gratuitos, três etapas, uma rodada: como a ordem de cada cadeia foi medida, e a ordem escolhida. | ok (2026-12-16) |
