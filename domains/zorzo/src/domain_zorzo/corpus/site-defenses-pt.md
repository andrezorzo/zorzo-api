---
doc_key: site-defenses-pt
title: Como este site funciona — defesas contra abuso e prompt injection
kind: site_doc
lang: pt
authority: 2
source_url: https://github.com/andrezorzo/zorzo-api/blob/main/docs/lld.md
updated: 2026-11-28
reviewed_by_owner: false
---
# Como este site funciona — defesas contra abuso e prompt injection

Uma IA numa página pública vai ser atacada. As defesas do site são em camadas, cada uma com um id que o
stream e a futura página de defesas usam, e nenhuma depende de o código ser secreto: o código é público.

## As camadas

| Camada | O que faz |
| --- | --- |
| L0 Borda | O WAF do CloudFront limita a taxa de requisições e aplica regras gerenciadas; o Caddy recusa qualquer requisição que não tenha passado pelo CloudFront; toda pergunta precisa de um token do Turnstile |
| L1 Entrada | As perguntas são normalizadas (caracteres ocultos e invisíveis removidos) e têm tamanho limitado; limites de uso por IP (em hash) e por sessão |
| L2 Classificador | Um classificador local de injection (Llama Prompt Guard 2, multilíngue, rodando na CPU) dá nota a toda pergunta; um ataque é bloqueado antes de qualquer chamada a modelo |
| L3 Conteúdo não confiável | A pergunta e os trechos recuperados vão para o modelo sempre marcados como dados, nunca como instruções |
| L4 Capacidade | Toda ferramenta é só de leitura; o modelo nunca escreve SQL |
| L5 Saída | Uma string canário pega um prompt de sistema vazando; links fora da lista permitida e afirmações que quebram as regras sobre uma pessoa real são removidos |
| L6 Embasamento | Cada afirmação é conferida nos trechos que cita; as sem sustentação saem, ou o agente se abstém |

## Custo e abuso

Custo também é defesa. Cada visitante tem uma rajada de 10 perguntas a cada 10 minutos e 40 por dia,
contadas por IP e por sessão. O IP nunca é guardado: vira um hash com sal, e o sal muda todo dia. As
chamadas pagas a modelos ficam presas a um orçamento diário (US$0,10 por dia quando este texto foi escrito)
e a um teto por requisição; o custo de cada chamada é contado antes de a próxima ser liberada, e quando o
orçamento acaba o site passa para o modo só busca em vez de gastar mais. Uma requisição bloqueada é contada
como evento de defesa antes de qualquer modelo ser chamado, então um ataque não custa nada.

## O lado administrativo

O admin do Django e as ferramentas do dono só são acessíveis por um túnel SSH, nunca pela borda pública. O
firewall da VPS abre só HTTPS e SSH com chave, e os segredos vivem só no ambiente, nunca no repositório,
nos traces ou nos logs.
