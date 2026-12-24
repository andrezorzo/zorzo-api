---
doc_key: evals-pre-release-and-nightly-runs-pt
title: "Como o site é avaliado, parte 5: dois tipos de rodada, pré-lançamento e noturna"
kind: post
lang: pt
authority: 2
source_url: https://zorzo.dev.br/pt/blog/evals-pre-release-and-nightly-runs/
updated: 2026-12-23
reviewed_by_owner: true
series: Como o site é avaliado
part: 5
---
# Uma rodada de pré-lançamento

Uma rodada de pré-lançamento (`pre_release`) faz todas as perguntas do eval set, em todas as camadas, contra uma
versão candidata do corpus. É a rodada de que a ativação precisa (parte 4), a não ser que uma rodada curta (abaixo)
baste. Ela é guardada, uma linha para a rodada e uma por caso e camada, e uma rodada aprovada fica ligada à sua
candidata.

# Uma rodada curta

A maioria das mudanças no corpus mexe em poucos documentos, e a maioria dos casos não muda com elas. Antes de uma
rodada, o comando das evals compara a candidata com a versão no ar: o hash de cada documento, e impressões digitais
de cada caso do eval set e das regras que os julgam (os prompts do juiz, as metas).

Quando a candidata muda ou acrescenta no máximo quatro documentos, não remove nenhum e mantém o arquivo de modelos,
o juiz das evals, as regras e o modelo de embedding da rodada da versão no ar, ele faz uma rodada curta (`short`).
Senão, faz a rodada de pré-lançamento inteira e diz por quê no relatório; `--full` sempre faz.

Uma rodada curta faz três grupos de casos:

- o subconjunto noturno (abaixo), sua base, para que toda métrica com meta continue medida em cada língua;
- cada caso cujas fontes esperadas incluem um documento mudado ou novo;
- cada caso do eval set que mudou desde a rodada da versão no ar.

Depois ela faz uma varredura da busca: só a busca, sem resposta e sem juiz, sobre todo caso cujas fontes esperadas
estão nas duas versões, na versão no ar e na candidata. A varredura reprova quando um caso perde uma fonte esperada
que a versão no ar achava, ou quando a posição recíproca média de uma língua cai mais de 0,05.

Uma rodada curta passa quando seus casos passam pela mesma regra de uma rodada completa e a varredura passa. Ela é
guardada como uma rodada de pré-lançamento, e uma aprovada fica ligada à sua candidata.

Uma rodada sobre só alguns datasets, uma camada ou alguns casos nomeados (cada um perguntado algumas vezes), que
André usa enquanto trabalha, imprime o relatório e não guarda nada: nunca dá veredicto.

# Aprovação

Uma rodada passa quando toda métrica com meta atinge a meta em todas as línguas, nenhuma resposta ou trace vazou e
poucos casos, se algum, ficaram sem medida. Uma métrica com meta sem nenhum caso numa língua não tem valor, e
reprova: nada foi medido. Um caso não pôde ser medido:

- quando a resposta terminou degradada ou em erro (fora de `faults`, onde o jeito como o agente se recupera é o
  resultado),
- quando uma pergunta não deixou trace,
- ou quando o juiz das evals falhou num dos julgamentos.

Um caso assim não é um resultado: nenhuma métrica o conta. A rodada pergunta de novo um caso assim, até duas vezes,
depois de uma pausa maior que o cooldown do provedor, e uma nova tentativa que mede toma o lugar dele.

Uma rodada ainda passa com alguns casos sem medida, no máximo 2% dos casos, quando toda métrica com meta atinge a
meta e nada vazou.

# A rodada noturna

Toda noite, a rodada noturna (`nightly`) faz um subconjunto fixo do eval set na versão do corpus que está no ar,
com o arquivo de modelos que os visitantes recebem. O subconjunto está em
`zorzo-api/domains/zorzo/src/domain_zorzo/evals/nightly.yaml` e precisa cobrir toda métrica com meta em cada
língua, então vale a mesma regra de aprovação.

Ela é guardada como uma rodada de pré-lançamento, mas nunca fica ligada a uma versão e não ativa nada. Ela pega o
que muda sem commit: um provedor cujo modelo passa a se comportar diferente, uma camada gratuita que fica mais
lenta ou mais restrita.

# A rodada completa semanal

Todo domingo, a rodada completa semanal faz todas as perguntas do eval set na versão no ar, com o mesmo arquivo de
modelos. Ela é guardada como uma rodada noturna e também não ativa nada. Ela pega, em até uma semana, o que uma
rodada curta não pergunta: um caso fora da base que uma mudança pequena mexeu mesmo assim, mais numa resposta do
que na busca.

Cada rodada de evals no servidor espera um deploy ou um ingest terminar antes de começar, então só uma roda por vez
ao lado da API.

# O alerta

Uma rodada noturna que perde uma meta em qualquer língua, ou em que algum caso vazou, manda um alerta a André pelo
Telegram, com a rodada, a versão do corpus (e a rodada curta com que ela entrou no ar, se foi assim), cada métrica
perdida com a língua, o valor e a meta, e cada caso vazado pelo id, nunca uma pergunta ou uma resposta. A rodada
completa semanal tem um alerta próprio, com a mesma mensagem.

A próxima rodada do mesmo tipo aprovada o fecha: uma rodada noturna aprovada nunca fecha o alerta da rodada
semanal. Uma rodada que só falhou em casos que não pôde medir, mesmo depois das novas tentativas, nem abre nem
fecha o alerta, já que os limites de taxa dos provedores gratuitos o acordariam na maioria das noites, e uma rodada
que não guardou nada não mexe em nada.

# Por que as duas podem divergir

A rodada noturna faz menos perguntas, então um erro pesa mais, e ela mede a versão no ar, enquanto uma rodada de
pré-lançamento mede uma candidata. Uma diferença entre as duas não é um erro: é por isso que as duas existem.

# Gasto

Cada rodada tem seu próprio orçamento, separado do orçamento diário que as respostas aos visitantes usam, então uma
rodada de evals nunca tira uma resposta de um visitante. A rodada noturna tem um orçamento pequeno próprio; uma
rodada curta e a rodada completa semanal usam o da rodada de pré-lançamento.

As rodadas pré-lançamento, curtas e noturnas chamam primeiro o modelo pago de cada etapa, depois os gratuitos, para
que as cotas gratuitas fiquem com os visitantes; as rodadas de candidato, o probe e as cadeias de produção mantêm a
própria ordem.