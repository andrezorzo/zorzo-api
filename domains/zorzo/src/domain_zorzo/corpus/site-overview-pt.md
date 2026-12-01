---
doc_key: site-overview-pt
title: Como este site funciona — visão geral, stack e hospedagem
kind: site_doc
lang: pt
authority: 2
source_url: https://github.com/andrezorzo/zorzo-api/blob/main/docs/hld.md
updated: 2026-11-28
reviewed_by_owner: true
---
# Como este site funciona — visão geral, stack e hospedagem

O zorzo.dev.br é o site profissional do André. O visitante faz perguntas sobre o trabalho dele e um agente de
IA responde a partir de um corpus de documentos que o próprio André revisou, citando uma fonte para cada
afirmação. Os riscos conhecidos de uma IA numa página pública (alucinação, prompt injection, abuso e custo)
não ficam escondidos: são contidos por defesas que o site mede. André constrói o site sozinho, e o código é
escrito num fluxo de trabalho assistido por IA, descrito abaixo. Todo o código é público no GitHub, sob
licença MIT, em dois repositórios: o zorzo-api (o backend e os documentos de projeto) e o zorzo-site (o front
estático).

## Como o código é escrito

André decide o que construir e agentes de IA de código (Claude Code) escrevem a maior parte do código, dentro
de um fluxo fixo que o mantém no controle de cada mudança. O fluxo segue o que ele aprende na pós-graduação
em Engenharia de Software com IA da Full Cycle Tech:

1. **Documentos primeiro.** O product brief, os designs de alto e de baixo nível (HLD e LLD) e os registros
   de decisão (ADRs) vêm antes do código. Cada feature ganha um PRD e uma spec, e a spec é quebrada em
   tarefas pequenas.
2. **Um plano por tarefa.** Antes de qualquer código, cada tarefa ganha um plano com os critérios de aceite e
   como cada um será provado. André aprova o plano, que entra em commit e fica congelado.
3. **Testes primeiro.** Os agentes implementam o plano com desenvolvimento guiado por testes (TDD), muitas
   vezes várias tarefas em paralelo, cada uma na sua git worktree.
4. **Revisão antes do push.** Toda mudança passa por uma rodada de simplificação, um code review e, quando
   mexe com logs, segredos, configuração, erros ou autenticação, uma revisão de segurança. As correções são
   revisadas de novo até uma rodada voltar limpa. André também revisa pessoalmente o código gerado e o
   questiona: por que essa abordagem, o que acontece num caso de borda, se uma biblioteca já faz isso. Uma
   pergunta sem boa resposta vira uma correção, um teste novo ou uma mudança nos documentos de projeto.
5. **Verificação completa e merge.** Lint, checagem de tipos, os testes unitários e end-to-end e a CI
   precisam passar, e só o André faz o merge de um pull request.
6. **Estudo.** Depois de cada mudança integrada, André estuda como o código novo funciona e por que foi
   construído assim, para saber explicar cada parte do site.

## Três partes

- **O front:** uma página estática com um cérebro 3D animado e uma caixa de perguntas. Cada ponto de luz do
  cérebro é um trecho do corpus; enquanto a resposta é produzida, acendem os trechos que o agente lê.
- **A API:** onde o agente roda. Ela recupera trechos, escreve a resposta, confere cada afirmação nas
  fontes e transmite cada etapa para o navegador à medida que acontece.
- **Painéis públicos** (planejados para depois do lançamento): traces das respostas, resultados das evals,
  ataques bloqueados, custo e a lista de fontes.

## Stack

- **Backend:** Python 3.13 num workspace uv, FastAPI para a API com streaming, LangGraph e LangChain para o
  agente, Django para os painéis, LiteLLM para chamar os provedores de modelos e LangSmith para os traces.
- **Dados:** um único Postgres 17 com pgvector guarda o corpus, os vetores e o índice de texto completo, os
  limites de uso, o orçamento, o estado das conversas e os traces.
- **Modelos locais:** o Ollama calcula os embeddings (bge-m3); um cross-encoder multilíngue pequeno reordena
  os trechos na CPU, e um classificador local (Llama Prompt Guard 2) examina as perguntas atrás de prompt
  injection. Built with Llama.
- **Modelos de resposta:** uma cadeia com os planos gratuitos de vários provedores (OpenRouter, Groq, NVIDIA
  NIM, Google AI Studio) e, como reserva, o OpenRouter pago, preso a um orçamento diário pequeno.
- **Front:** HTML, CSS e módulos JavaScript puros, sem framework e sem etapa de build, e Three.js no cérebro.

## Hospedagem

O site estático fica num bucket S3 privado atrás do CloudFront, no plano gratuito de preço fixo do
CloudFront, que já inclui o WAF. O backend roda numa única VPS sempre ligada, na Contabo, na região US
East, com docker compose: Caddy como proxy reverso, a API, o painel, o Postgres, o Ollama e um job de
ingestão que roda e termina. O navegador enxerga uma origem só: o CloudFront manda `/api/*` e `/dash/*`
para a VPS e o resto para o bucket. O Cloudflare Turnstile barra bots, o UptimeRobot vigia a
disponibilidade e os alertas chegam ao André pelo Telegram.

O orçamento faz parte do projeto: o custo recorrente fica abaixo de US$10 por mês. Não há ambiente de
staging nem redundância: o portão de evals, um smoke test depois de cada deploy e o rollback automático
ocupam esse lugar. Os deploys saem do GitHub Actions, que gera a imagem, publica no registro do GitHub e
atualiza a VPS por SSH.

## Feito para ser adaptado

O backend é um núcleo genérico de RAG e agente. Tudo o que é específico do André (o corpus, os prompts, as
intenções de pergunta, as evals) é conteúdo e configuração num pacote de domínio separado, então o mesmo
núcleo serviria a outro domínio, como um escritório de advocacia buscando nos seus processos, trocando essas
partes e não o código. Qualquer pessoa consegue rodar o sistema inteiro localmente, sem as contas do dono:
o Ollama substitui os provedores e o Turnstile usa a chave de teste.
