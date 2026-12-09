---
doc_key: site-code-map-pt
title: Como este site funciona — mapa do código
kind: site_doc
lang: pt
authority: 2
source_url: https://github.com/andrezorzo/zorzo-api
updated: 2026-12-09
reviewed_by_owner: true
---
# Como este site funciona — mapa do código

O código do site está em dois repositórios públicos no GitHub, ambos com licença MIT: o zorzo-api
(github.com/andrezorzo/zorzo-api), com o backend, a infraestrutura e os documentos de projeto, e o
zorzo-site (github.com/andrezorzo/zorzo-site), com o front estático. O cérebro lê os dados do corpus que o
backend publica, então um corpus novo chega a ele sem build do site. As páginas, como os posts e o FAQ, saem
do build do zorzo-site, e uma mudança no corpus mergeada no zorzo-api dispara esse build sozinha.

## zorzo-api: o backend

Um workspace uv com um pacote núcleo compartilhado e quatro aplicações, em três imagens (o job de evals roda na
imagem da API), rodando com docker compose numa VPS alcançada só por um Cloudflare Tunnel.

| Pasta | O que tem lá |
| --- | --- |
| `packages/core/` | O núcleo genérico, `rag_core`: o grafo do agente (`agent/`), os serviços (gate, guard, route, retrieval, verification, answer cache, redaction, o model gateway), o pipeline de ingestão (`ingest/`: front matter, gate, chunking, publicação), o harness de evals (`evals/`) e os adaptadores para Postgres e pgvector, Ollama, os rerankers, o classificador de injection, LiteLLM, LangSmith, Turnstile, gitleaks e Telegram |
| `apps/api/` | A aplicação FastAPI: as rotas HTTP (`/api/v1/ask`, health), o stream SSE e o gate das requisições; ela junta o núcleo e o domínio na inicialização |
| `apps/dashboard/` | A aplicação Django: as páginas públicas em `/dash`, o schema do banco e as migrações, e o comando noturno de retenção |
| `apps/ingest/` | O job de ingestão: do corpus a uma nova versão, depois ativação e publicação |
| `apps/evals/` | O job de evals: roda o harness de evals numa versão do corpus |
| `domains/zorzo/` | Tudo o que é específico do André: o corpus, os prompts, as intenções de pergunta, as perguntas de exemplo, os datasets de evals e as configurações do domínio (idiomas, tipos de documento, contato, domínios permitidos em links) |
| `config/` | Configuração versionada: as cadeias de modelos, os limites (de uso, timeouts, orçamento, retenção) e as metas das evals |
| `contracts/` | O JSON Schema do stream SSE, contra o qual o front é testado |
| `infra/` | O arquivo do Docker compose, o Dockerfile e as units e timers do systemd, e em `infra/terraform/` o Terraform da borda na Cloudflare (Pages, o WAF, DNS) |
| `tests/` | A suíte de testes, com versões falsas do OpenRouter, do Turnstile e do alertador |
| `docs/` | O product brief, o HLD, o LLD, os ADRs (registros de decisão), o roadmap e o PRD, a spec e as tarefas de cada feature |

Trocar de domínio é uma configuração (`DOMAIN`), que escolhe a pasta em `domains/`; o núcleo não muda.

## zorzo-site: o front

Páginas estáticas geradas pelo Astro, uma URL por idioma, e módulos JavaScript, servidas pelo Cloudflare Pages.

| Caminho | O que tem lá |
| --- | --- |
| `src/pages/`, `src/components/`, `src/layouts/` | As páginas em cada idioma (início, blog, página não encontrada) e as partes delas |
| `src/content.config.ts`, `src/markdown/` | O que o build lê (as rodadas do blog, e o FAQ, a narrativa e os posts do corpus do zorzo-api) e as regras de Markdown que ele aplica |
| `src/i18n/` | O texto das páginas em inglês e em português |
| `src/scripts/main.js` | A inicialização: introdução, dados publicados e, quando pode rodar, o cérebro |
| `src/scripts/scene/` | O cérebro 3D: onde cada chunk fica, os shaders, a renderização e os impulsos |
| `src/scripts/ui/` | A interface: introdução, cartões de navegação, a caixa de perguntas com as etapas e o painel de resposta, o indicador de saúde do backend, o token do Turnstile |
| `src/scripts/data/` | O carregador dos dados publicados e o cliente da API, com um leitor SSE próprio e pequeno |
| `public/assets/data/` | `brain.json` (os pontos da superfície do cérebro, gerados a partir de uma malha 3D) e `entities.json` (empresas, tecnologias e projetos que acendem quando são citados) |
| `src/vendor/three/`, `public/assets/fonts/` | O Three.js e a fonte JetBrains Mono, servidos pelo próprio site |
| `functions/`, `edge/` | A função de borda na frente da API, do painel e dos dados publicados |
| `tools/` | Scripts Python que geram os dados do cérebro e a imagem estática, servem o site localmente e gravam streams de teste |
| `tests/` | Testes de build sobre conteúdo de teste, testes de navegador com Playwright sobre streams gravados e os dados publicados do corpus de teste, e testes da borda |

No cérebro, a região de cada chunk vem do tipo de documento: currículo, narrativa e FAQ no lobo frontal,
projetos no lobo temporal, documentos do site no lobo parietal, posts no lobo occipital. Chunks de sentido parecido ficam próximos na
superfície. Sem WebGL, ou com movimento reduzido, uma imagem estática substitui o cérebro e todo o resto
funciona igual. O modelo do cérebro é derivado do "Brain Model" de Nevit Dilmen (NIH 3D), sob CC BY-SA 4.0.
