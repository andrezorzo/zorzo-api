---
doc_key: dashboard-overview-activity-pt
title: "A visão geral do painel: atividade"
kind: post
lang: pt
authority: 2
source_url: https://zorzo.dev.br/pt/blog/dashboard-overview-activity/
updated: 2026-12-10
reviewed_by_owner: true
series: Lendo o painel
part: 2
---
# A janela

[A visão geral](https://zorzo.dev.br/dash/?lang=pt) abre com os números de atividade: quanto o agente recebe de
perguntas, com que rapidez responde e com que frequência acerta. Eles cobrem uma janela de 7 ou 30 dias, escolhida
pelos botões acima dos números ou por `?window=` no endereço, e 30 por padrão.

Uma janela são dias UTC inteiros, hoje incluído, cada um começando às 00:00 UTC. Toda pergunta da janela conta,
também as ocultas da exibição pública ou removidas por André, já que uma contagem não mostra a pergunta. Um trace
que passou do seu tempo público, que expirou, deixa de contar.

Todos esses números vêm da tabela `public_traces`, uma linha por pergunta, e de `trace_spans`, uma linha por passo
de cada pergunta.

# Os números de destaque

- **Conversas:** quantas conversas diferentes perguntaram na janela. Uma conversa é contada por um hash com chave
  do id dela, a coluna `session_hash`, que nunca aparece.
- **Perguntas:** quantas perguntas foram feitas, uma por trace.
- **Tempo mediano e tempo p95:** o tempo da pergunta até o fim da resposta, entre os traces que registraram um.
  Metade das perguntas levou menos que a mediana, e 95 de cada 100 levaram menos que o p95. Os dois são valores
  reais da janela, não médias entre dois deles.
- **Sucesso:** a parte das perguntas que terminou respondida, como resposta reaproveitada do cache, ou com o
  agente dizendo que a resposta não está nas fontes dele. São os resultados em que o agente fez seu trabalho a
  partir das fontes. Um bloqueio, uma recusa, uma resposta só busca ou um erro não são sucesso.
- **Fallback:** entre as perguntas que chamaram um modelo, a parte em que pelo menos um passo precisou cair para o
  modelo seguinte da sua cadeia, porque uma entrada anterior bateu no limite de requisições, estourou o tempo ou falhou, ou
  foi pulado enquanto esfriava.
- **Tokens de entrada e de saída:** as somas dos tokens que todos os passos mandaram aos modelos e receberam de
  volta.

Conversas e perguntas mostram 0 quando não há nenhuma. Os tempos, as taxas e os tokens mostram um traço quando não
há nada para medir: nenhum tempo registrado, nenhuma pergunta na janela, ou nenhuma pergunta que chamou um modelo.

# Assuntos

Os assuntos mostram sobre o que os visitantes perguntam. Cada pergunta a que o router deu um intent, como
`about_andre` ou `about_system`, conta uma vez, e cada barra é a parte daquele intent entre essas perguntas. Os
nomes dos intents aparecem como foram guardados, em inglês. Uma pergunta que terminou antes do router, como uma
que o guard bloqueou, não tem intent e não conta.

# Fontes mais citadas

Esta lista mostra em que documentos as respostas mais se apoiam. Um documento conta uma vez para cada resposta da
janela que publicou pelo menos uma claim citando um trecho dele. Só contam claims publicadas: uma claim que a
verificação julgou confirmada ou confirmada em parte.

A página lê as claims guardadas em cada trace e segue os ids de chunk delas até as tabelas `chunks` e `documents`.
Ela lista as sete primeiras, com o título e o tipo de cada documento. O link dela abre a página de fontes, com o
número de documentos da versão do corpus no ar.

# Perguntas por dia × resultado

Uma coluna por dia UTC da janela, dividida pelo jeito como cada pergunta terminou: respondida, não está nas minhas
fontes, recusada, só busca, bloqueada ou erro. Uma resposta reaproveitada conta como respondida. Um trecho alto de
erro, ou uma sequência de bloqueadas, aparece neste gráfico antes de qualquer outro lugar. Passe o mouse ou toque
numa coluna para ver os números, que também estão numa tabela para leitores de tela.

# Tempo por passo × dia

Este quadro mostra para onde vai o tempo de uma resposta. Para cada passo do pipeline (guard, route, cache,
retrieve, rerank, tools, assess, reformulate, answer, verify, repair, finish) e cada dia UTC dos últimos 14, ele dá
o tempo médio dos spans daquele passo, em milissegundos, entre as perguntas daquele dia.

Um passo sem span naquele dia mostra um traço, e um passo que não rodou nesses dias não tem coluna. O tempo de cada
chamada de ferramenta fica dentro do tempo do passo tools. Ele não segue a janela.

Quando o navegador consegue desenhar WebGL 2, um gráfico 3D substitui a tabela: os dias de um lado, os passos do
outro, e a altura de cada barra o seu tempo médio. Arraste para girar, ou toque numa barra numa tela de toque. Sem
WebGL 2 ou sem JavaScript, a tabela fica.

# Perguntas recentes

As seis perguntas públicas mais novas, qualquer que seja a janela, cada uma com a hora, o resultado e o tempo
total, e um link para o seu trace. Só entram perguntas respondidas, respostas reaproveitadas e perguntas fora das
fontes, e só as liberadas para exibição pública, nem removidas por André nem expiradas. Uma pergunta bloqueada
nunca aparece aqui: ataques aparecem só como contagem, na página de defesas.
