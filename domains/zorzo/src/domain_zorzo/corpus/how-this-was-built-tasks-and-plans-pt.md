---
doc_key: how-this-was-built-tasks-and-plans-pt
title: "Como este site foi feito: tarefas e planos"
kind: post
lang: pt
authority: 2
source_url: https://zorzo.dev.br/pt/blog/how-this-was-built-tasks-and-plans/
updated: 2026-12-10
reviewed_by_owner: true
series: Como este site foi feito
part: 2
---
# Tarefas: to-tasks

Esta parte vai da spec de uma funcionalidade a um plano aprovado por tarefa, com as regras como o
`zorzo-api/AGENTS.md` as dizia na data acima. A `to-tasks`, que começa quando o André a digita, quebra a spec em
tarefas.

Cada uma é uma tracer bullet: uma fatia estreita, mas completa, por todas as camadas, do schema à interface e aos
testes, que pode ser mostrada ou conferida sozinha e cabe numa janela de contexto nova. Uma refatoração que
facilita a mudança vem primeiro.

Cada tarefa nomeia as tarefas que a bloqueiam, e os bloqueios dão as ondas: as tarefas que podem começar juntas.

Os bloqueios não dizem o que pode rodar ao mesmo tempo, então a skill procura decisões compartilhadas: duas tarefas
sem bloqueio entre si que tomariam, cada uma, a mesma decisão, como um campo, uma regra ou o formato de um
contrato. Essa decisão vai para uma tarefa anterior que bloqueia as duas, ou as duas são encadeadas.

Os critérios ganham ids estáveis, `AC1`, `AC2`, nunca renumerados nem reaproveitados. Uma refatoração mecânica
ampla segue expandir–contrair: a forma nova ao lado da antiga, os pontos de chamada em lotes, e depois a forma
antiga removida.

# Uma onda em paralelo

As tarefas de uma onda são planejadas ao mesmo tempo, cada uma no seu git worktree, para as sessões nunca dividirem
uma cópia de trabalho. O arquivo da tarefa as mantém separadas: "Decisions owned" lista o que a tarefa decide, e
"Decisions consumed" nomeia cada decisão que ela usa e a tarefa dona dela.

Duas tarefas que só mexem no mesmo arquivo ainda podem rodar em paralelo, porque um conflito de texto se resolve no
merge; duas que tomariam a mesma decisão, não. O zorzo-site não tem planejamento próprio: uma tarefa do front é
planejada e acompanhada no zorzo-api, e o código dela entra no zorzo-site num pull request que nomeia a tarefa.

# O plano: plan-task

A `plan-task` planeja uma tarefa quando o André a digita, para que ele aprove, antes de existir código, o contrato
que a tarefa cria e como cada critério será provado. Ela lê a tarefa, a spec, o PRD, o glossário, as seções do HLD
e do LLD e os ADRs que a tarefa toca, e o código que ela vai mudar. Ela para, dizendo o motivo:

- quando uma tarefa que bloqueia não está concluída,
- quando a funcionalidade não tem spec, porque um plano executa as decisões da spec em vez de tomá-las,
- ou quando o plano da tarefa já está em commit.

Quando a tarefa constrói infraestrutura, como um cliente, um retry, uma fila ou um cache, ela procura antes uma
biblioteca mantida e registra o veredito. Cada critério ganha a sua marca (um tipo de teste, uma revisão humana ou
um documento), um cenário Dado/Quando/Então e o teste previsto.

Cada rota, evento e tabela que a tarefa cria, muda ou remove é escrito, com o critério que o prova. As decisões
trazem as alternativas descartadas, uma em aberto traz uma recomendação, e o plano lista os documentos que
atualiza.

# O plan commit

A skill para sem fazer o commit. Ela passa a tarefa para "em andamento", mostra no chat só o caminho do plano e as
decisões em aberto, e espera. O André revisa no chat, citando um critério ou uma seção, e cada mudança que ele pede
é feita no plano antes de as decisões em aberto aparecerem de novo.

Só quando ele aprova, sem nenhuma decisão em aberto, a skill faz o plan commit: o plano, a tarefa e os documentos
que ele atualiza, sozinhos num commit. Quando a tarefa muda o que o HLD ou o LLD registram, esse texto entra aqui,
para os documentos descreverem a regra antes de o código existir.

> A partir daí o plano fica congelado como o registro do que foi aprovado. Só o André o descongela, e uma decisão
> que se mostra errada durante o trabalho é corrigida na spec, no LLD ou numa tarefa nova, nunca no plano.

# A pasta da tarefa

Cada tarefa tem uma pasta dentro da pasta da sua funcionalidade: a tarefa, o plano e só registros daquela tarefa.
Um registro é um roteiro de teste manual, o resultado de uma medição, as capturas de uma conferência visual, os
detalhes de revisão adiados ou os riscos residuais aceitos, em Markdown ou imagens. Código, fixtures de teste e
configuração nunca entram lá.

Só o plano congela no plan commit; os registros são escritos durante o trabalho e entram com o pull request da
tarefa. O número de uma tarefa nunca muda, porque comentários no código e planos congelados o citam, e uma tarefa
acrescentada depois pega o próximo número livre.

# Situação

Uma tarefa passa de a fazer para em andamento com o seu plan commit, e para concluída com o pull request que a
entrega. Uma tarefa que o André abandona vira cancelada, com um `cancelled.md` na pasta dizendo a decisão e o
porquê; o plano, se estava em commit, fica como registro, e ela conta como fechada para as tarefas que bloqueava. A
situação de uma funcionalidade mora no roadmap:

1. planejada,
2. PRD pronto,
3. spec pronta,
4. em andamento a partir do primeiro plan commit de uma das suas tarefas,
5. e concluída com o pull request da última.

A parte 3 segue uma tarefa do plan commit ao código integrado.
