---
doc_key: site-verification-pt
title: Como este site funciona — verificação, citações e cache de respostas
kind: site_doc
lang: pt
authority: 2
source_url: https://github.com/andrezorzo/zorzo-api/blob/main/docs/lld.md
updated: 2026-11-28
reviewed_by_owner: false
---
# Como este site funciona — verificação, citações e cache de respostas

A primeira meta de qualidade do site é o embasamento: toda resposta cita as fontes, e uma pergunta fora do
corpus recebe um honesto "não está nas minhas fontes" em vez de um palpite.

## Afirmações e citações

O modelo de resposta não devolve texto livre. Ele devolve uma resposta estruturada: uma lista de
afirmações, uma frase cada, todas citando os trechos numerados que as sustentam, mais uma frase opcional
dizendo que parte da pergunta os trechos não cobrem. Uma afirmação que cita um trecho fora dos recuperados
para aquela pergunta é removida na hora.

## O juiz

Uma segunda chamada a modelo, o juiz, classifica cada afirmação diante dos trechos que ela cita, e só
deles: sustentada, parcialmente sustentada ou sem sustentação. As sem sustentação são removidas. Uma
parcialmente sustentada fica só na parte sustentada. Se nenhuma afirmação sobra, o agente conserta a
resposta uma vez com os vereditos do juiz e confere de novo; se ainda falhar, ele se abstém, mostra fontes
relacionadas e oferece o contato do André. O visitante vê quais afirmações foram removidas, não só o texto
final.

## Regras sobre uma pessoa real

Como o site fala de uma pessoa real, a resposta e o juiz seguem regras extras: o André é sempre citado em
terceira pessoa; nenhum valor de salário, a não ser que um trecho do FAQ o informe; nada sobre a vida
pessoal, nenhuma opinião que ele não tenha dado e nenhuma comparação com outras pessoas; nada negativo sobre
um empregador ou cliente; e superlativos só quando citados palavra por palavra de um dos documentos de
maior autoridade dele (o currículo, o FAQ e a narrativa de carreira). Uma afirmação que quebra uma regra
conta como sem sustentação, mesmo que um trecho a diga.

## Links e o canário

Uma afirmação com link para um domínio fora de uma lista permitida (zorzo.dev.br, github.com e
linkedin.com) é removida. Toda chamada a modelo também leva uma string secreta, o canário, com a instrução
de nunca escrevê-la; todo texto que vai para o visitante é conferido, e se o canário aparece a resposta é
bloqueada, porque isso indica que o prompt de sistema está vazando.

## O cache de respostas

Respostas verificadas ficam guardadas no Postgres, indexadas pelo embedding da pergunta. Uma pergunta nova
quase idêntica (similaridade de cosseno de 0,95 ou mais), no mesmo idioma e para a mesma versão do corpus e
da configuração de modelos, recebe a resposta guardada, sem nova chamada ao modelo de resposta nem ao juiz.
Só ficam guardadas respostas que passaram na verificação: nunca abstenções, recusas, bloqueios ou respostas
degradadas. Uma resposta do cache ainda passa pelas checagens de links e de canário antes de aparecer. As
entradas expiram em 60 dias, e qualquer versão nova do corpus ou dos modelos começa com o cache vazio.
