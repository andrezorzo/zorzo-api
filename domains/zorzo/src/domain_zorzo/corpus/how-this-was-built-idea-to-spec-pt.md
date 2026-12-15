---
doc_key: how-this-was-built-idea-to-spec-pt
title: "Como este site foi feito: da ideia à spec"
kind: post
lang: pt
authority: 2
source_url: https://zorzo.dev.br/pt/blog/how-this-was-built-idea-to-spec/
updated: 2026-12-10
reviewed_by_owner: true
series: Como este site foi feito
part: 1
---
# O caminho numa visão

O André constrói o site sozinho. Ele decide o que construir, e agentes de código com IA (Claude Code) escrevem a
maior parte do código, por um caminho só:

1. um product brief, depois a arquitetura (HLD, LLD e ADRs);
2. por funcionalidade, um PRD, uma spec e as tarefas dela;
3. por tarefa, um plano que ele aprova num plan commit próprio, código escrito com o teste primeiro, um ciclo de
   revisão, um pull request e um merge decidido pela faixa de risco.

Tudo é Markdown no repositório zorzo-api, que também é o issue tracker. Cada passo é conduzido por uma skill: um
conjunto de instruções que um agente carrega. A maioria vem de duas fontes públicas com licença MIT, o [repositório
do curso da Full Cycle](https://github.com/devfullcycle/imersao-ia1) e as [skills do Matt
Pocock](https://github.com/mattpocock/skills), com algumas mudanças locais.

As regras moram em `zorzo-api/AGENTS.md`, e, quando uma skill discorda dele, o `AGENTS.md` vence. Esta série as
descreve como estavam na data acima, e esse arquivo é a fonte atual. Esta parte vai da ideia à spec; a parte 2
cobre as tarefas e os planos, e a parte 3 o código, a revisão e o merge.

# Os documentos do projeto

Antes de qualquer funcionalidade, o projeto tem os seus documentos em `docs/`:

- O product brief diz o que é construído e para quem: o escopo da primeira versão, o que fica de fora e como o
  sucesso é medido.
- O HLD diz como o sistema é organizado e por quê: as partes, como elas conversam e as decisões.
- O LLD diz como cada parte funciona por dentro, num nível que permite programar sem adivinhar: regras, valores,
  estados, tabelas e rotas.
- Um ADR registra uma decisão com as alternativas descartadas, numa numeração só para o HLD e o LLD.
- O roadmap lista as funcionalidades, as dependências entre elas e a situação de cada uma, e o glossário guarda as
  palavras do domínio, usadas em todos os documentos.

> Uma regra os mantém coerentes: cada fato tem um dono, e todo outro documento aponta para ele pelo documento e
> pelo título da seção, nunca por uma cópia que pode divergir.

# O brief: product-brief

A `product-brief` transforma uma ideia num brief escrito, por entrevista, no começo de um produto cujo escopo ainda
não está escrito. Ela percorre um molde, uma rodada por seção: nomeia a seção, faz de uma a quatro perguntas
numeradas, sugere uma resposta só quando o que o usuário já contou dá base para ela, e espera antes da próxima
seção, porque uma resposta pode mudar as seguintes.

O que o usuário não sabe é escrito "a definir" e listado como questão em aberto: nenhum número, preço ou
concorrente é inventado. As métricas de sucesso são poucas, cada uma com uma meta e um prazo. A skill sempre grava
um rascunho, e só o dono diz que o brief está pronto.

# A arquitetura: hld e lld

A `hld` e a `lld` escrevem os dois documentos de design, cada uma em três modos:

- O modo criar monta o documento por entrevista, seção a seção.
- O modo revisão confere o documento inteiro e só começa a pedido.
- O modo atualizar é uma mudança pontual no meio de outra tarefa, como uma integração trocada ou um valor novo, sem
  entrevista.

A fronteira entre os dois é uma pergunta: isto muda quando o código é refatorado sem mudar o desenho? Se muda, é do
LLD. O LLD marca cada módulo, tabela, rota e tarefa como existente, planejado ou a detalhar, para que nenhuma frase
como "hoje o código tem" envelheça sem aviso.

Uma decisão vira ADR só quando é difícil de reverter, surpreenderia quem lê sem o contexto e veio de uma escolha
real. O `AGENTS.md` põe o modo atualizar no caminho: uma tarefa que muda o que o HLD ou o LLD registram carrega a
skill antes de editar o arquivo.

# Uma funcionalidade: prd

Uma funcionalidade é algo que um visitante consegue fazer, descrito sem detalhe técnico, e o número dela é dado uma
vez e nunca muda. A `prd` escreve os requisitos de produto dela quando a funcionalidade é planejada. Antes de
escrever uma linha, ela faz pelo menos duas perguntas de esclarecimento: por que agora, o que prova que funcionou e
que restrições os documentos ainda não guardam. O PRD segue então um esquema fixo:

- um resumo com o problema, a solução e os critérios de sucesso;
- personas, histórias de usuário e critérios de aceite;
- o que não é objetivo;
- numa funcionalidade com IA, o que o agente pode fazer e nunca faz, e como a saída dele é avaliada;
- e os riscos de produto, cada um com uma mitigação.

O sucesso aponta para as métricas do brief pelo nome, nunca para um indicador novo que ninguém mede. O PRD não traz
caminhos de arquivo nem código, que envelhecem rápido, nem arquitetura, que é da spec.

# Testando a ideia: grilling e domain-modeling

A `grill-with-docs`, que só começa quando o André a digita, carrega duas skills. A `grilling` o entrevista sem
trégua sobre uma árvore de design, em que cada decisão se ramifica nas que dependem dela.

Ela pergunta em rodadas: cada rodada traz todas as perguntas cujos pré-requisitos já estão resolvidos, numeradas,
cada uma com uma resposta recomendada, escrita de modo que "sim" a aceite. Buscar fatos é trabalho do agente; as
decisões são do André. Ela termina quando nenhum ramo fica pressuposto em silêncio.

A `domain-modeling` trabalha junto:

- contesta um termo que conflita com o glossário,
- propõe uma palavra precisa para uma vaga,
- testa relações com cenários de borda,
- confere afirmações contra o código
- e escreve os termos do glossário no momento em que se firmam, não num lote no fim,
- e oferece um ADR só quando uma decisão passa nos três testes.

# A spec: to-spec

A `to-spec` também só começa quando digitada, e não entrevista: resume a conversa e o código na spec da
funcionalidade. Primeiro ela esboça os pontos de teste (seams), onde a funcionalidade será testada: os que já
existem antes dos novos, o mais alto possível e o menor número possível, idealmente um. O André os confirma antes
de a spec ser escrita. A spec tem seções fixas:

- o problema e a solução do ponto de vista do usuário,
- uma lista longa de histórias de usuário,
- as decisões de implementação (módulos, interfaces, schema, contratos),
- as decisões de teste (o que faz um bom teste, que módulos, exemplos anteriores),
- o que fica fora de escopo
- e observações.

Como o PRD, não traz caminhos de arquivo nem código. A spec segue o HLD, o LLD e os ADRs, apontando para eles, e a
parte 2 parte dela.
