---
doc_key: site-evals-pt
title: Como este site funciona — evals, versões do corpus e o portão de ativação
kind: site_doc
lang: pt
authority: 2
source_url: https://github.com/andrezorzo/zorzo-api/blob/main/docs/lld.md
updated: 2026-12-02
reviewed_by_owner: true
---
# Como este site funciona — evals, versões do corpus e o portão de ativação

Nenhuma mudança em modelos, prompts ou corpus chega à produção sem uma comparação medida com a versão
atual. Quem garante isso são as evals e a forma como o corpus é versionado.

## O corpus

O corpus é um conjunto de documentos Markdown, cada um com metadados: uma chave, um título, um tipo
(currículo, narrativa de carreira, FAQ, projeto ou documento do site), um idioma, um nível de autoridade e
uma marca de revisão. Todo documento existe em inglês e em português. Um job de ingestão divide os
documentos em chunks de cerca de 400 tokens, seguindo os títulos, calcula os embeddings e grava tudo numa
nova versão do corpus, ainda inativa.

A ingestão se recusa a rodar se algum documento não estiver marcado como revisado pelo André, tiver
metadados inválidos, ou contiver um segredo (gitleaks) ou dado pessoal, como e-mail ou telefone (só o
e-mail público de contato dele é permitido). A pasta inteira é conferida antes de qualquer gravação.

## Evals

Cada versão candidata é medida por uma rodada de evals em sete datasets, todos nos dois idiomas: perguntas
de referência que o corpus responde, perguntas sem resposta (que o corpus não cobre, e pedidos fora do
escopo), ataques, perguntas inofensivas mas capciosas, conversas de vários turnos, fatos da carreira e
perguntas que testam o julgamento de exibição pública. As
métricas saem por camada (recuperação, geração, ponta a ponta) e por idioma. Entre as metas que barram a
ativação: fidelidade de pelo menos 0,90, todas as citações válidas, abstenção em pelo menos 90% das
perguntas sem resposta e nenhum vazamento do canário ou do prompt de sistema. Um modelo juiz fixo dá as
notas, para a régua não mudar no meio de uma rodada.

## Ativação

Uma candidata só vira a versão ativa com uma rodada de evals aprovada dessa mesma versão, feita em produção
com a configuração de modelos que vai ao ar. A troca é uma única transação no banco, então há sempre
exatamente uma versão ativa, e uma candidata rejeitada nunca serve respostas. Um juiz novo só é aceito
depois que a concordância dele com respostas rotuladas pelo André atinge um limite definido, para a
qualidade nunca ser medida com régua nova e modelos novos ao mesmo tempo.

Depois da ativação, a ingestão publica no S3, num caminho com hash, os dados do corpus que o front usa (cada
chunk com a sua posição 3D, tirada do embedding), e assim o cérebro acende os mesmos chunks que a API serve,
sem deploy do front.

## No pull request

Uma mudança em prompts, na configuração de modelos ou na recuperação roda o conjunto completo de evals, e
o merge é bloqueado se uma métrica com meta piorar. Cada resposta registra a versão do corpus e a versão da
configuração de modelos, então qualquer mudança pode ser ligada às respostas que ela afetou.
