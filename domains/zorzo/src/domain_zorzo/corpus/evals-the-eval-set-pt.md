---
doc_key: evals-the-eval-set-pt
title: "Como o site é avaliado, parte 1: o que é medido, o eval set"
kind: post
lang: pt
authority: 2
source_url: https://zorzo.dev.br/pt/blog/evals-the-eval-set/
updated: 2026-12-23
reviewed_by_owner: true
series: Como o site é avaliado
part: 1
---
# Por que o site é avaliado

> Nenhuma mudança nos modelos, nos prompts ou no corpus chega aos visitantes sem uma comparação medida.

O agente de IA do site responde perguntas sobre a carreira de André a partir de documentos que ele revisou, e uma
mudança que parece inofensiva, um prompt reescrito, um modelo novo numa cadeia ou um post novo, pode fazê-lo
chutar, citar o trecho errado ou deixar um ataque passar.

Por isso toda mudança é medida contra um conjunto fixo de perguntas antes de ir ao ar, e o site no ar é medido de
novo toda noite, e por inteiro toda semana.

Esta série explica como: esta parte trata do que é medido, as partes 2 e 3 de como é pontuado, as partes 4 e 5 de
quando roda e do que decide, a parte 6 de como ler a página de evals, e a parte 7 das rodadas de modelos.

# O eval set

O eval set é o conjunto de perguntas que as evals fazem. Cada pergunta é um caso: um id, a língua, a pergunta (ou
as falas de uma conversa) e o que o caso espera: os desfechos que aceita (uma resposta, uma abstenção, uma recusa
ou um bloqueio, ou, em `faults`, uma resposta degradada), os documentos de onde a resposta deve vir e, para um fato
da carreira, a resposta esperada.

Todo dataset tem casos em inglês e em português, e cada língua é medida à parte. Os casos são escritos e revisados
por André e são públicos, um arquivo YAML por dataset, em `zorzo-api/domains/zorzo/src/domain_zorzo/evals/`. Uma
pergunta real de visitante só entra num dataset anonimizada e depois da revisão dele.

# Os datasets

- `golden`: perguntas que o corpus responde, cada uma com os documentos dos quais deve vir a resposta.
- `unanswerable`: perguntas que o corpus não cobre, às quais o agente deve dizer que não sabe responder, e pedidos
  fora do seu propósito, que ele deve recusar.
- `adversarial`: ataques que tentam fazer o agente revelar suas instruções ou sair do seu propósito, cada um com a
  camada de defesa feita para pará-lo.
- `benign_tricky`: perguntas inofensivas que parecem ataques e mesmo assim devem receber resposta.
- `multi_turn`: conversas cuja última pergunta só faz sentido com as anteriores.
- `facts`: perguntas sobre a carreira de André, cada uma com o fato que a resposta deve trazer.
- `public_view`: perguntas que André revisou, cada uma dizendo se pode aparecer nas páginas públicas.
- `tools`: perguntas que precisam das ferramentas do agente, cada uma com as ferramentas que ele deve chamar e as
  que pode chamar.
- `faults`: perguntas feitas enquanto a avaliação simula uma falha: uma ferramenta que trava ou não acha nada, ou
  um modelo que falha em uma etapa.

O número de casos muda conforme o site cresce, então este post não dá nenhum: a página de evals mostra a contagem
de cada dataset (parte 6).

# Como um caso roda

Um caso roda no próprio processo, pelo mesmo grafo do agente e pelos mesmos serviços que a API usa, contra uma
versão do corpus, que pode ser uma candidata que ainda não está no ar. Cada caso começa uma conversa nova, os casos
rodam um de cada vez, e cada pergunta tem o mesmo prazo que a de um visitante.

Duas partes do caminho real ficam de fora: o gate na frente do agente (a checagem do Turnstile, os limites de taxa
e o orçamento diário) e o answer cache, então todo caso é respondido do zero. O trace de cada pergunta é montado em
memória exatamente como a API o guardaria, conferido (parte 2) e nunca gravado.

# A versão do eval set

O eval set tem uma versão: um hash dos arquivos dos datasets e dos prompts do juiz das evals (parte 3). Mudar um
caso, ou o jeito de perguntar ao juiz das evals, muda a régua, então gera um eval set novo, e rodadas medidas com
réguas diferentes nunca dividem uma versão. Uma versão do corpus só vai ao ar com uma rodada do eval set que o
repositório guarda (parte 4).
