---
doc_key: how-this-was-built-code-to-merge-pt
title: "Como este site foi feito: do código ao merge"
kind: post
lang: pt
authority: 2
source_url: https://zorzo.dev.br/pt/blog/how-this-was-built-code-to-merge/
updated: 2026-12-10
reviewed_by_owner: true
series: Como este site foi feito
part: 3
---
# Construindo: a skill implement

Esta parte segue uma tarefa do plan commit ao código integrado, com as regras como o `zorzo-api/AGENTS.md` as dizia
na data acima. A `implement`, que começa quando o André a digita, constrói a tarefa e nunca edita o plano. Quando o
plano tem critérios com marca de teste, ela chama a `tdd` com eles, a marca, o cenário e o teste previsto de cada
um, e roda só os testes ligados aos arquivos que mudou.

Ela escala em vez de decidir: para e pergunta quando o trabalho precisa de uma decisão que a tarefa e o plano não
tomam e que outra tarefa em andamento também tomaria ou que precisa mudar algo que outra tarefa em andamento usa,
ou quando um critério, um item do contrato ou uma decisão do plano precisa mudar. A correção aprovada vai para a
spec, o LLD ou uma tarefa nova. Depois os passos seguem em ordem:

1. o commit,
2. o ciclo de revisão,
3. a conferência da tarefa,
4. os registros (o HLD ou o LLD pelo modo atualizar, os critérios e a situação da tarefa, e a virada do roadmap na
   última tarefa de uma funcionalidade),
5. e a verificação completa, uma vez.

O pull request só é aberto quando o André pede, e o merge nunca é da skill.

# O teste primeiro: tdd

A `tdd` é o ciclo do vermelho ao verde, e a referência que faz esse ciclo produzir testes que valem a pena manter.
Um bom teste confere o comportamento por interfaces públicas e se lê como uma especificação, então sobrevive a uma
refatoração. Os testes moram nos seams, as fronteiras públicas onde o comportamento é observado, e só nos seams
combinados antes do primeiro teste. O ciclo tem três regras:

- vermelho antes do verde, com só o código suficiente para passar;
- uma fatia por vez, um seam, um teste e uma implementação mínima;
- e nenhuma refatoração dentro do ciclo, porque ela é da revisão.

A skill nomeia três antipadrões:

- o teste acoplado à implementação, que quebra quando o código é refatorado sem mudar o comportamento;
- o teste tautológico, cujo valor esperado é calculado do jeito que o código calcula;
- e o fatiamento horizontal, todos os testes primeiro e todo o código depois.

# O ciclo de revisão

Nenhum código chega ao GitHub antes da revisão. Sobre o diff ainda não revisado, as passadas seguem em ordem:

1. A `simplify`, uma skill do Claude Code, revisa o código mudado buscando reaproveitamento, simplificação e
   eficiência, e aplica as correções; ela não caça bugs.
2. A `code-review`, também do Claude Code, procura bugs de correção num nível de esforço, e o projeto a roda no
   nível `high`.
3. Quando o diff toca logs, segredos, configuração, erros ou autenticação, vem em seguida uma revisão de segurança
   do diff, que o `AGENTS.md` chama de `security-review`.

> Uma correção vinda de uma revisão é código novo, então passa pelo mesmo ciclo, e o ciclo só termina quando uma
> rodada volta sem nada aceito.

Quando um padrão de biblioteca afeta a segurança, como logs, tracebacks ou a renderização de erros, ele é conferido
no código instalado, não de memória.

# O que um achado vira

Um achado de correção, ou outro importante, é corrigido, e a correção é revisada de novo, até uma rodada não ter
nenhum. Uma lacuna de cobertura heurística vira um caso de teste, ou um risco aceito escrito no arquivo de risco
residual da tarefa.

Um detalhe menor nunca é corrigido na tarefa e nunca abre outra rodada: ele é registrado, com o arquivo, o problema
e a correção sugerida, no `review-nits.md` da pasta da tarefa, que entra no pull request dela, para uma tarefa de
limpeza posterior. Os detalhes do zorzo-site vão para o arquivo da tarefa no zorzo-api. Isso mantém o ciclo finito:
só o que afeta a correção o mantém rodando.

# O pull request

O trabalho acontece numa branch criada a partir da `main`, nunca na própria `main`. Os commits seguem os
conventional commits (`docs:`, `feat:`, `fix:`), curtos e focados no porquê.

A descrição segue o molde do repositório: o pull request de uma tarefa traz o título da tarefa, um resumo, o
caminho do plano e uma seção "Criteria", com um item por `AC<n>`, dizendo o teste que o prova ou o que quem revisa
confere e onde. Qualquer outro pull request diz o que muda, por quê e o que revisar. Nem os commits nem os pull
requests levam linhas de atribuição a IA.

# Merge por faixa de risco

O merge é decisão do André, definida pela faixa de risco da mudança. A faixa vem do que o diff toca, não de quem o
escreveu, e um diff fica com a faixa mais alta entre os seus arquivos. A revisão de um agente nunca conta como a
aprovação dele. Há três faixas:

- A baixa cobre só registros de decisões que ele já tomou: um plan commit que ele aprovou, os registros de uma
  tarefa, mudanças de situação e caixas marcadas, e texto de documento que ele aprovou. O agente faz o merge assim
  que a CI passa, sem perguntar de novo.
- A média cobre código, testes, configuração, texto do corpus e do conjunto de evals, e texto de design que ele não
  aprovou; o agente só faz o merge quando ele autoriza aquele pull request ou tarefa.
- A alta cobre os workflows de CI, a infraestrutura e o deploy, segredos e a ligação de ambiente, autenticação,
  migrações de banco e o próprio `AGENTS.md`: ele lê o diff e autoriza aquele pull request pelo nome.

Um merge recusado nunca é contornado.

# Segredos, custos e dependências

As chaves de API moram só em arquivos de ambiente, nunca no código, e um agente confere só que uma chave está
definida, sem nunca imprimi-la ou registrá-la em log. Nenhuma chamada paga, a um modelo ou serviço pago, é feita
sem o André pedir, então os testes e as execuções locais usam fakes.

Antes de escrever infraestrutura, como um cliente, um retry, um breaker, uma fila ou um cache, o agente procura uma
biblioteca mantida e registra o veredito no plano. Uma dependência nova é fixada numa versão lançada há pelo menos
duas semanas.

Com as faixas de merge, essas regras deixam os agentes escreverem a maior parte do código enquanto o André guarda
as decisões: o que construir, o que cada plano promete e o que chega à `main`.
