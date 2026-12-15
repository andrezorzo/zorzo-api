---
doc_key: dashboard-overview-status-pt
title: "A visão geral do painel: status e orçamento"
kind: post
lang: pt
authority: 2
source_url: https://zorzo.dev.br/pt/blog/dashboard-overview-status/
updated: 2026-12-10
reviewed_by_owner: true
series: Lendo o painel
part: 3
---
# Status agora

A coluna da direita da [visão geral](https://zorzo.dev.br/dash/?lang=pt) diz se o agente consegue responder agora,
com quais modelos, e quanto está gastando. O painel de status mostra o estado que a própria API gravou, na tabela
`gateway_states`, na hora em que um cooldown muda e de novo a intervalos regulares. A página mostra o estado como foi gravado e nunca o
recalcula.

- **O modo:** modo normal, ou modo só busca com o motivo: os modelos estão indisponíveis, o orçamento de hoje
  acabou, ou a cota gratuita se esgotou. No modo só busca o agente não escreve resposta e lista as fontes que
  encontrou. A linha diz quando o estado foi registrado, em UTC.
- **Desconhecido:** a API marca até quando o estado dela vale. Quando ainda não há estado, ou o estado passou
  desse prazo, ou não pode ser lido, o painel diz "estado desconhecido", com a hora do último estado quando há um,
  e nada do conteúdo dele. Um estado velho nunca aparece como se fosse o atual.
- **Os provedores:** cada provedor de modelos, disponível, ou cada uma das suas entradas que está esfriando, com o
  stage, o modelo, quando o resfriamento acaba e o código de status que o causou. Um provedor esfria depois de
  falhar ou de bater no limite de requisições, e o gateway o pula até lá.

# Uptime

A linha de uptime vem do UptimeRobot, um serviço externo que fica conferindo se o site responde. Um processo em
segundo plano traz os números dele para a tabela `external_snapshots`, e o painel mostra o mais novo: a parte do
tempo no ar, numa janela em dias, com a hora em que foi obtido.

O número tem uma casa decimal e é arredondado para baixo, então nunca mostra mais uptime do que foi medido. Sem
nenhum snapshot, a linha diz que o uptime está indisponível.

# Cadeia ativa

A cadeia ativa lista os modelos que cada passo do pipeline usa, lidos do arquivo de modelos que a API roda. Cada
stage, como route ou answer, mostra suas entradas como `provider/model`, em ordem de fallback: o gateway tenta a
primeira e passa para a seguinte quando uma falha ou esfria. A entrada paga é marcada "pago" e vem por último,
então só roda quando as gratuitas não conseguem. Uma entrada que está esfriando aparece em pausa.

O painel lê o arquivo com um leitor próprio e pequeno, já que nunca importa o código da API. A cadeia só aparece
quando o SHA-256 do arquivo bate com o que a API carregou por último, como registrado no estado dela. Do contrário
o painel diz que a cadeia em execução é desconhecida, já que um arquivo diferente do que a API roda enganaria; um
arquivo que ele não consegue ler mostra a cadeia como indisponível.

# Orçamento de hoje

O agente usa modelos gratuitos primeiro, e um modelo pago só como última entrada de uma cadeia. O gasto pago tem um
orçamento diário de US$0,10, contado por dia UTC, para que todo visitante veja o mesmo "hoje". O medidor mostra o
gasto pago de hoje, da tabela `budget_daily` que a API grava, contra esse teto.

O arco dele se enche com a parte gasta e fica cheio no teto ou acima dele, enquanto o número em si mostra o valor
real. Uma marca no arco mostra o corte do pago, em 80% do orçamento: passado esse ponto, as entradas pagas param e
as gratuitas continuam respondendo. No teto, toda pergunta é respondida no modo só busca até o dia UTC seguinte.

Chamadas gratuitas custam zero nessa tabela. O teto e o corte são lidos do arquivo de limites da API quando o painel
inicia.

# Gasto diário

Uma coluna por dia UTC dos últimos 14, hoje incluído, com o teto como uma linha que atravessa o gráfico. Um dia sem
linha na tabela não gastou nada. O gráfico não segue a janela, e um teto alterado redesenha os dias passados contra
o novo, já que a tabela não guarda o teto de cada dia. Uma coluna perto da linha indica um dia em que o modelo pago
foi muito necessário.

# Custo médio por resposta

O custo médio das respostas da janela, como os traces o guardam: as perguntas que terminaram respondidas ou como
resposta reaproveitada, na janela escolhida para os números de atividade. Mostra um traço quando não há resposta
na janela.

A média e o orçamento podem discordar. Uma chamada paga que foi acertada sem resposta, como uma que estourou o
tempo depois que o provedor pode tê-la cobrado, entra no orçamento mas não no custo de nenhuma resposta. Então o
orçamento pode crescer num dia em que a média não se mexe.
