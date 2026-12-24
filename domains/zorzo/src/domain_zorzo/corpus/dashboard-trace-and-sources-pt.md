---
doc_key: dashboard-trace-and-sources-pt
title: O trace de uma resposta e a página de fontes
kind: post
lang: pt
authority: 2
source_url: https://zorzo.dev.br/pt/blog/dashboard-trace-and-sources/
updated: 2026-12-19
reviewed_by_owner: true
series: Lendo o painel
part: 4
---
# Chegando a um trace

Toda pergunta feita no site deixa um trace: o registro de como a resposta foi feita. A página dele é
`https://zorzo.dev.br/dash/t/<id>`, aberta pelas perguntas recentes da visão geral ou pelo link embaixo de uma
resposta no site, na língua em que o visitante lê o site. O id é um UUID aleatório, então não dá para achar um
trace chutando.

Um trace fica público por 30 dias, e o cabeçalho da página diz quando a pergunta foi feita e quando o link expira.
Depois disso, a página responde "Este trace expirou", com status 404, como faz para um id que não existe.

André também pode tirar um trace das páginas públicas de propósito, e então a página responde "Este trace foi
removido", com status 410. A página lê uma linha da tabela `public_traces` e os spans dela em `trace_spans`,
gravados pela API quando a resposta terminou, e, para os trechos que só uma ferramenta devolveu, os chunks e
documentos deles nas tabelas `chunks` e `documents`.

# O cabeçalho

O cabeçalho dá o resultado (respondida, resposta reaproveitada, não está nas minhas fontes, recusada, bloqueada,
só busca ou erro) e a pergunta, ou "[oculta: não exibida em público]" quando André não a liberou para exibição
pública. Depois vêm o tempo total, o custo total, o custo estimado, a língua, o intent que o router deu, a versão do corpus de que a
resposta saiu e os primeiros caracteres da versão da config. dos modelos.

Embaixo, uma nota explica uma resposta que não saiu normal:

- que camada do guard bloqueou a pergunta e por quê,
- por que o agente respondeu no modo só busca,
- que as fontes encontradas não cobrem a pergunta,
- que a pergunta está fora do que o agente responde,
- que a resposta foi reaproveitada de uma anterior, então os passos depois do cache não rodaram, com um link
  para o trace da resposta anterior enquanto ele é público,
- ou que o pedido encontrou um bug.

Uma última linha diz o que as defesas fizeram: o guard deixou a pergunta passar, ou uma das camadas dele falhou e
foi pulada enquanto as outras rodaram.

O custo total é o que as chamadas de modelo da resposta custaram, como o trace guarda: US$0 quando modelos gratuitos
responderam. O custo estimado é o que as mesmas chamadas teriam custado se cada uma tivesse rodado no modelo pago: os
tokens de entrada e de saída de cada passo guardado ao preço da entrada paga do stage dele, no arquivo de modelos que
o painel lê agora.

Nunca é dinheiro gasto. Ele mostra um traço, com uma linha dizendo por quê, quando o arquivo de modelos não tem preço
pago para todos os stages. A estimativa de uma resposta reaproveitada cobre só as chamadas dela, não as da resposta
que ela reaproveitou.

# Claims

Uma resposta é publicada como claims, cada uma uma frase que precisa ter apoio nas fontes que cita. A página lista
toda claim que a verificação julgou, com o veredito: confirmada, confirmada em parte, removida por não ter apoio
nas fontes, ou não coberta pelas fontes. Cada claim traz suas citações como `[n]`, os números das fontes
encontradas mais abaixo. Passe o mouse ou toque numa claim para destacar as fontes dela, e o contrário também.

# Linha do tempo

A linha do tempo tem uma linha por passo por que o pedido passou, na ordem em que começaram, cada uma uma barra
posicionada sobre o tempo total do pedido. Uma linha dá o passo, o tempo dele, o modelo que o rodou e o provedor,
ou "sem chamada de modelo", os tokens de entrada e de saída, e o custo; uma linha com modelo também dá, embaixo do custo, a estimativa dela ao preço
pago, marcada "est.".

Quando um passo precisou ir para o modelo seguinte da cadeia, a linha é marcada fallback, com o motivo: a entrada
anterior bateu no limite de requisições, estourou o tempo ou falhou, ou foi pulada enquanto esfriava.

Quando o agente chamou uma ferramenta, cada chamada é uma linha própria logo abaixo do passo tools: a ferramenta, o
argumento, o status (ok, nada encontrado, indisponível ou recusada) e "do cache" quando o resultado da mesma
chamada foi reaproveitado. Um passo que o prazo do pedido cortou aparece como "cortado: começou e não terminou". A
linha acima da linha do tempo conta os passos, as chamadas de ferramenta, os fallbacks e o tempo total.

Uma linha embaixo da linha do tempo dá o preço pago que as estimativas usam, por milhão de tokens de entrada e de
saída, um par por stage quando os preços dos stages diferem, e diz que a estimativa supõe que nenhum modelo gratuito
respondeu, então não é dinheiro gasto.

A estimativa de cada linha é arredondada sozinha e a do cabeçalho uma vez só, então as linhas podem somar alguns
milionésimos de dólar a mais ou a menos que o cabeçalho.

# Fontes encontradas

As fontes encontradas são os trechos que a busca trouxe, numerados em ordem, então o `[n]` de uma claim aponta para
um deles. Os que a resposta cita levam o número entre colchetes. Cada um tem o documento, um trecho e dois scores:

- **Similaridade:** quão perto o trecho está da pergunta em significado, o cosseno dos vetores deles. Um traço
  quer dizer que só a busca por palavras o encontrou.
- **Rerank:** o score do reranker pago, que escolheu os melhores trechos, ou o do cross-encoder local quando o
  pago não respondeu, ou o score combinado da busca quando nenhum nível de rerank respondeu. A linha de rerank do
  trace diz qual.

Depois deles, na sequência da numeração, vêm os trechos que só uma ferramenta devolveu, sem scores: um documento
aberto inteiro ou uma busca por tipo, marcados pela ferramenta e pelo argumento da chamada. Os trechos deles são
lidos do corpus, que é público.

Um trecho que a busca também encontrou leva a mesma marca. Uma fonte de ferramenta citada que não é um chunk do
corpus, como um projeto, é listada com o link quando tem um, senão com o id da passagem, e sem trecho.

Uma resposta reaproveitada não buscou nada. A seção dela, "Fontes da resposta reaproveitada", lista os trechos
que as claims dela citam, lidos do corpus, com um traço nos dois scores, já que os da busca anterior não foram
guardados.

# A página de fontes

[A página de fontes](https://zorzo.dev.br/dash/sources?lang=pt) lista de onde o agente tira as respostas: todo
documento da versão do corpus no ar, com título, tipo, língua e data, a da última atualização de André. O cabeçalho
dá o número de documentos e a versão do corpus.

Um título leva à página do documento quando ele tem uma na web, como um post do blog ou uma seção do site. As
fontes mais citadas da visão geral levam para cá. Sem versão no ar, a página diz que o agente está sem fontes no
momento.
