---
doc_key: site-privacy-pt
title: Como este site funciona — o que fica guardado e por quanto tempo
kind: site_doc
lang: pt
authority: 2
source_url: https://github.com/andrezorzo/zorzo-api/blob/main/docs/lld.md
updated: 2026-12-02
reviewed_by_owner: true
---
# Como este site funciona — o que fica guardado e por quanto tempo

Os visitantes são anônimos: não há contas nem login. A LGPD e o GDPR se aplicam, já que o André está no
Brasil e os visitantes podem vir de qualquer lugar do mundo, inclusive dos Estados Unidos e da Europa. O
projeto não guarda nenhum dado pessoal de visitante que a sua limpeza consiga encontrar.

## O que nunca fica guardado

- **O endereço IP:** vira um hash com sal assim que entra na aplicação, só para os limites de uso, e o sal
  muda todo dia. O IP original nunca é guardado, registrado em log ou enviado a terceiros.
- **Dados pessoais nas perguntas:** antes de serem guardadas, as perguntas passam por uma limpeza de
  e-mails, telefones, números de documentos e de cartões e segredos. Um nome escrito numa pergunta não
  pode ser detectado com segurança, então uma pergunta assim fica fora das páginas públicas e é apagada no
  fim da sua retenção.

## Quem responde às perguntas

As respostas são escritas por modelos de IA de outras empresas. A pergunta do visitante, com os trechos dos
documentos do site de que ela precisa, é enviada ao plano gratuito do Google AI Studio e ao OpenRouter, que a
repassa ao provedor do modelo. O Google pode usar o que o seu plano gratuito recebe para melhorar os seus
produtos, e os planos gratuitos de outros provedores podem fazer o mesmo; por isso, não escreva dados pessoais
numa pergunta. O endereço IP nunca é enviado.

## Retenção

| Dado | Guardado por |
| --- | --- |
| Estado da conversa | Até 30 minutos sem uso |
| Traces públicos das respostas (com dados removidos) | 30 dias |
| Registro de perguntas (com limpeza) | 90 dias |
| Eventos de defesa (requisições bloqueadas) | 90 dias |
| Logs de infraestrutura | 14 dias |
| Cache de respostas | 60 dias |
| Versões antigas do corpus | 30 dias |
| Traces completos no LangSmith (mascarados) | 14 dias, a retenção do provedor |

Um job noturno apaga o que expirou. O banco tem backup toda noite num bucket S3 separado, com teste de
restauração mensal; o corpus e os dados do cérebro não entram no backup, porque podem ser refeitos a partir
do repositório.

## Traces públicos

Toda resposta tem um trace: cada etapa, o modelo, os tokens, o custo e a latência. O LangSmith recebe o
trace completo com os dados pessoais mascarados, e o Postgres guarda uma cópia pública, sem esses dados, que
as futuras páginas de transparência mostram. O André pode tirar um trace da vista pública.
