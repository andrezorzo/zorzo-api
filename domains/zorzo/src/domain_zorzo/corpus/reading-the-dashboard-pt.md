---
doc_key: reading-the-dashboard-pt
title: Lendo o painel
kind: post
lang: pt
authority: 2
source_url: https://zorzo.dev.br/pt/blog/reading-the-dashboard/
updated: 2026-12-23
reviewed_by_owner: true
series: Lendo o painel
part: 1
---
# As páginas

O painel do site, em [zorzo.dev.br/dash/](https://zorzo.dev.br/dash/?lang=pt), mostra em público como o agente
trabalha: o que perguntaram a ele, quanto custou cada resposta, como ele é testado e o que ele bloqueou. São cinco
páginas públicas. As abas, em ordem, são as quatro que respondem a uma pergunta cada:

- **Visão geral** (`/dash/`): quanto o agente é usado, com que rapidez e qualidade responde, se está no ar e
  quanto gasta.
- **Avaliações** (`/dash/evals`): como o agente se saiu nos testes feitos antes de cada versão, toda noite e toda
  semana.
- **Defesas** (`/dash/defenses`): que ataques as camadas de defesa bloquearam, e como o agente foi nos casos de
  ataque dos testes.
- **Fontes** (`/dash/sources`): de que documentos o agente tira as respostas.

A quinta página é o trace de uma resposta, `/dash/t/<id>`, aberto pelas perguntas recentes da visão geral ou pelo
link embaixo de uma resposta no site. Ele mostra, passo a passo, como aquela resposta foi feita. O admin de André
é privado, acessado só por um túnel SSH, e uma página de logs ainda não existe.

# O que toda página faz

Cada página fica em inglês ou em português, escolhido por `?lang=en` ou `?lang=pt` no endereço; sem nenhum dos
dois, fica em inglês. A troca EN e PT no topo mantém as outras escolhas da página, como a janela da visão geral.
Texto guardado, como uma pergunta, uma claim ou o título de um documento, aparece como foi guardado, na língua em
que foi escrito.

As páginas são montadas no servidor e ficam em cache na borda por pouco tempo, então um número pode estar um pouco
atrasado. O cabeçalho da visão geral diz quando a página foi montada, em UTC, e por quantos segundos no máximo a
cópia é mantida.

Todo número e todo texto estão no HTML. Os scripts só acrescentam: o gráfico 3D do tempo por passo, as dicas dos
gráficos e da linha do tempo do trace e, no trace, o destaque entre uma claim e suas fontes. Sem JavaScript, ou
sem WebGL, cada número continua lá, no HTML, e cada gráfico também tem uma tabela.

Algumas coisas nunca aparecem numa página pública. Uma pergunta que André não liberou para exibição pública
aparece como "[oculta: não exibida em público]". Um ataque real aparece só como contagem, nunca o texto dele. Uma
conversa é contada por um hash com chave do id dela, e o próprio hash nunca aparece.

# De onde vêm os dados

O painel é um app Django separado, em `zorzo-api/apps/dashboard/`. Ele nunca roda o agente: só lê o que a API, as
evals e o ingest gravaram no Postgres. Então cada número é uma linha que alguém gravou, não algo que a página
calcula por conta própria.

O que cada página lê:

- **Visão geral:** os traces públicos e seus spans, o orçamento diário, os snapshots de uptime, o estado do gateway
  que a API grava, o arquivo de modelos e os chunks e documentos do corpus por trás das fontes mais citadas.
- **Trace:** um trace público e seus spans, o arquivo de modelos para o preço do custo estimado, e os chunks e
  documentos do corpus que uma ferramenta devolveu ou que uma resposta reaproveitada cita.
- **Avaliações:** as rodadas de evals, os resultados por caso e os snapshots do LangSmith.
- **Defesas:** os eventos de defesa e a rodada de evals atual.
- **Fontes:** os documentos da versão ativa do corpus.

Um trace é o registro de uma pergunta: o que chegou, cada passo com seu tempo, modelo, tokens e custo, as fontes
encontradas e as claims publicadas. Antes de ser guardado, ele passa por uma limpeza que tira dados pessoais e
segredos.

# A página de avaliações

[A página de avaliações](https://zorzo.dev.br/dash/evals?lang=pt) mostra a rodada que colocou no ar a versão atual
do corpus: a data, o veredito, cada métrica com uma frase simples, por camada e por língua, e as falhas.

Mostra também a rodada noturna no site no ar, a tendência entre versões, os links para os conjuntos de teste e os
números trazidos do LangSmith. Ela lê as tabelas `eval_runs` e `eval_results` e o snapshot do LangSmith. Como
lê-la, métrica por métrica, está em [Como ler a página de
evals](https://zorzo.dev.br/pt/blog/evals-reading-the-evals-page/), parte de "Como o site é avaliado".
