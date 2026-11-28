---
doc_key: site-pipeline-pt
title: Como este site funciona — o caminho de uma pergunta
kind: site_doc
lang: pt
authority: 2
source_url: https://github.com/andrezorzo/zorzo-api/blob/main/docs/hld.md
updated: 2026-11-28
reviewed_by_owner: false
---
# Como este site funciona — o caminho de uma pergunta

Quando o visitante pergunta algo, a pergunta passa por uma sequência fixa de etapas. O agente é uma máquina
de estados limitada, feita com LangGraph, e não um loop livre: ele pode reescrever a busca uma vez e
consertar a resposta uma vez, e a requisição inteira tem um limite de 20 segundos, então não tem como
disparar custo nem tempo.

## O portão de entrada

Antes de chamar qualquer modelo, a API confere um token do Cloudflare Turnstile (a prova de que o
visitante não é um bot), os limites de uso (por IP, guardado só como hash, e por sessão) e o orçamento do
dia. Na dúvida, recusa: se uma verificação não pode ser feita, a pergunta é recusada. As perguntas são
normalizadas (caracteres ocultos removidos) e limitadas a 500 caracteres.

## As etapas do agente

1. **Guard:** um classificador local dá uma nota de prompt injection para a pergunta; um ataque é
   bloqueado aqui, antes de qualquer chamada a modelo, e por isso não custa nada.
2. **Route:** um modelo classifica a intenção (carreira, o próprio site, projetos, contato ou fora do
   assunto) e transforma uma pergunta de continuação numa pergunta completa, usando a conversa até ali.
   Pedidos fora do assunto recebem uma recusa educada; pedidos de contato recebem as opções de contato do
   André.
3. **Cache:** uma pergunta quase idêntica a outra já respondida e verificada, para o mesmo corpus e os
   mesmos modelos, sai do cache de respostas.
4. **Retrieve:** uma busca híbrida no Postgres junta similaridade vetorial (pgvector, embeddings bge-m3 do
   Ollama) com busca por texto completo, funde os dois rankings com reciprocal rank fusion e fica com 20
   candidatos. Um reranker escolhe então os seis melhores trechos: primeiro o modelo de rerank de um
   provedor, um cross-encoder local se ele falhar e, em último caso, nenhum rerank.
5. **Assess:** avalia se os trechos respondem à pergunta e pode reformular a busca uma vez.
6. **Answer:** um modelo escreve a resposta como uma lista de afirmações, cada uma citando os trechos que a
   sustentam, transmitida enquanto é escrita.
7. **Verify:** cada afirmação é conferida nos trechos que ela cita; as sem sustentação são removidas, a
   resposta é consertada uma vez se preciso, ou o agente se abstém com "não está nas minhas fontes".

A resposta segue o idioma da pergunta, inglês ou português, e o corpus existe nos dois.

## Etapas ao vivo

A resposta volta como um stream de Server-Sent Events. Cada etapa manda um evento quando acontece, e o
front acende os trechos correspondentes no cérebro 3D; um heartbeat mantém viva a conexão nas etapas
silenciosas.

## Quando algo falha

O site degrada em vez de ficar em branco. Cada etapa tem uma cadeia de provedores de modelos: quando um
falha ou esgota a cota, é pulado, e um circuit breaker o deixa de fora por um tempo. Se nenhum modelo de
resposta está disponível, ou o orçamento do dia acabou, o site passa para o modo só busca: mostra as fontes
encontradas com um aviso, em vez de uma resposta escrita. Se o backend está fora do ar, a página estática
continua carregando e avisa que o backend está offline.

## Conversas

A visita guarda o contexto, então perguntas de continuação funcionam. A conversa fica ligada a uma sessão
anônima e recomeça depois de 30 minutos parada.
