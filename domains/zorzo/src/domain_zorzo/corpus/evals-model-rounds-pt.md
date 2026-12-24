---
doc_key: evals-model-rounds-pt
title: "Como o site é avaliado, parte 7: rodadas de modelos"
kind: post
lang: pt
authority: 2
source_url: https://zorzo.dev.br/pt/blog/evals-model-rounds/
updated: 2026-12-10
reviewed_by_owner: true
series: Como o site é avaliado
part: 7
---
# Por que a ordem é medida

Cada etapa que chama um modelo tem uma cadeia: primeiro modelos gratuitos, depois um modelo pago, preso ao
orçamento diário, para quando os gratuitos estão com limite de taxa ou fora do ar.

A ordem dos modelos gratuitos decide quem responde à maioria dos visitantes, então ela é medida, não chutada: um
modelo que passa numa checagem rápida ainda pode falhar com perguntas reais, e a qualidade varia entre provedores e
com o tempo. Uma rodada de modelos a mede com o mesmo harness das evals, rodado em outro modo.

# Como uma rodada roda

Uma rodada mede os candidatos gratuitos de uma etapa, um de cada vez. Cada candidato primeiro passa por uma sonda:
toda chamada que a etapa faz, em inglês e em português.

Um candidato que passa roda então sozinho na sua etapa, sem modelo pago atrás, sobre os datasets que exercitam essa
etapa:

- para `route`, `golden`, `unanswerable`, `adversarial`, `benign_tricky`, `multi_turn`, `public_view` e `tools`;
- para `answer`, `golden`, `facts` e `multi_turn`;
- para `judge`, o juiz da resposta, `golden` e `facts`.

Um limite de taxa, um timeout, uma resposta vazia ou uma resposta fora do formato conta contra ele. As outras
etapas mantêm a cadeia de produção, para que um candidato não seja culpado pelas falhas de outra etapa. `faults`
não entra em nenhuma rodada: mede a recuperação do agente, não um modelo.

# O que uma rodada não faz

A etapa de rerank não tem rodada: ela roda o reranker pago escolhido por medição, o rerank-2.5 da Voyage AI (ADR
0022), com o modelo local como reserva. A execução de um candidato é parcial: não guarda nada, não dá veredicto e
não pode pôr uma versão do corpus no ar.

# Os resultados

A execução de cada candidato grava um arquivo de resultados: a rodada, a etapa, o candidato, o commit, as versões
do eval set e do corpus, as linhas da sonda, as métricas da etapa por língua com valor, meta, veredicto e `n`, as
chamadas do candidato com as falhas por tipo e a latência, e os casos que não puderam ser medidos. Ele não traz
texto de pergunta nem de resposta, então o site o publica como está, em `zorzo-site/src/content/rounds/`.

# Os posts das rodadas

Cada rodada vira um post novo e datado neste blog, com tabelas montadas a partir dos arquivos de resultados, não
digitadas à mão, e os posts de rodadas anteriores ficam como histórico.

> A ordem de uma cadeia só muda depois de uma rodada por decisão de André, na configuração de modelos.

Este post não dá nenhum resultado de rodada nem a ordem atual: os posts das rodadas no blog dão.
