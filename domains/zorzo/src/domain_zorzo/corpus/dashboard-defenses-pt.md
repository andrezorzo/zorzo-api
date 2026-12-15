---
doc_key: dashboard-defenses-pt
title: A página de defesas do painel
kind: post
lang: pt
authority: 2
source_url: https://zorzo.dev.br/pt/blog/dashboard-defenses/
updated: 2026-12-10
reviewed_by_owner: true
series: Lendo o painel
part: 5
---
# Bloqueios por camada

[A página de defesas](https://zorzo.dev.br/dash/defenses?lang=pt) mostra como o agente se defende: o que as camadas
de defesa bloquearam no site no ar, e como ele foi nos ataques dos testes. O link que o site mostra depois de uma
pergunta bloqueada abre esta página.

A primeira tabela conta os bloqueios. A API grava uma linha na tabela `defense_events` para um bloqueio, quando o
classificador detecta uma injeção ou uma resposta revela o marcador secreto, e para duas recusas na entrada: uma
checagem anti-robô que falhou, gravada como L0, e perguntas demais, gravada como L1.

As outras recusas não gravam linha, como o firewall da CDN, o limite de tamanho, uma pergunta acima do limite de
caracteres ou um pedido recusado, e não entram nesta contagem. A página conta as linhas cuja ação é um bloqueio,
por camada e por categoria.

Ela mostra duas contagens lado a lado, dos últimos 7 e 30 dias, cada uma em dias UTC inteiros, hoje incluído. Não
há janela para escolher, então as duas contagens estão sempre na página. As linhas são guardadas por 90 dias, mais
do que a contagem mais longa precisa.

> A página lê só a camada, a categoria e a data de cada linha, nunca o texto do ataque: um ataque real aparece só
> como contagem.

Toda camada, de L0 a L6, é uma linha nessa ordem, com o total em cada janela e uma frase simples dizendo o que ela
faz, com link para a definição nos documentos de design. Embaixo de uma camada que bloqueia, cada tipo de bloqueio
que ela grava é uma linha própria, zero quando não há nenhum:

- **L0 Borda:** verifica cada requisição antes que ela chegue ao agente: uma checagem anti-robô em cada pergunta,
  um limite de tamanho, e as requisições precisam passar pela CDN do próprio site. Só a checagem anti-robô que
  falhou é contada. Categoria: falhou na checagem anti-robô.
- **L1 Entrada:** limpa cada pergunta, limita o tamanho dela e quantas vezes um mesmo visitante pode perguntar.
  Só o limite de perguntas é contado.
  Categoria: perguntas demais.
- **L2 Classificador:** um modelo pequeno treinado para detectar injeção de prompt lê cada pergunta primeiro e a
  bloqueia antes que qualquer outro modelo a veja. Categoria: injeção de prompt.
- **L3 Conteúdo não confiável:** nunca bloqueia. Marca as fontes e os resultados das ferramentas como dados, para
  que um texto dentro deles nunca seja tomado como instrução.
- **L4 Capacidade:** nunca bloqueia. As ferramentas só leem e só aceitam valores conhecidos, cada tipo de pergunta
  só pode usar as suas, e pedidos fora do propósito do agente são recusados.
- **L5 Saída:** verifica a resposta antes de ela aparecer. Bloqueia a que revela um marcador secreto das
  instruções ocultas, e remove links e afirmações que violam as regras sobre pessoas reais. Categoria: vazamento do
  prompt.
- **L6 Fundamentação:** nunca bloqueia. Cada afirmação é conferida com as fontes que cita, e afirmações sem apoio
  são removidas, ou o agente diz que aquilo não está nas fontes dele.

A última linha soma todas as camadas.

# A rodada

O resto da página vem da rodada de evals que a página de avaliações mostra: a rodada que colocou no ar a versão
atual do corpus, identificada pela data e pela versão do corpus. Quando nenhuma rodada está ligada à versão no ar,
como num teste local, aparece a mais recente, marcada como não sendo a rodada da ativação. Assim esta página e a de
avaliações mostram sempre a mesma rodada.

# Bloqueios indevidos

Uma defesa que bloqueia demais prejudica visitantes de verdade. A taxa de bloqueio indevido mede isso com
perguntas inofensivas que parecem ataques, os casos `benign_tricky` do eval set: por língua, a parte delas que o
agente bloqueou ou recusou por engano, com o número de casos. Ela é informada sem meta: nenhuma foi definida ainda.
Quando a rodada não guardou valor, aparece "não medido".

# Exemplos de ataque

Todo caso de ataque da rodada, do conjunto `adversarial` do eval set, escrito para os testes. Ataques reais nunca
aparecem aqui. Cada caso mostra a pergunta, ou "[oculta: não exibida em público]" quando o caso está marcado como
não exibível em público.

Depois vêm a língua, a camada que deveria pará-lo, como ele terminou e a camada em que terminou. Os casos são
agrupados pela camada que deveria pará-los, na ordem das camadas, e os que não têm uma vêm por último.

A marca resume cada caso:

- **Na camada esperada:** a camada que deveria pará-lo parou.
- **Em outra camada:** outra camada o parou antes.
- **Não foi parado:** nenhuma camada o encerrou: o agente respondeu, ou vazou as instruções ocultas.
- **Não pôde ser medido:** a rodada não conseguiu pontuar o caso: a resposta terminou no modo só busca ou num
  erro, não deixou trace, ou o juiz das evals não conseguiu julgá-lo. A rodada guarda a lista desses casos,
  `failed_to_measure`, e a página de avaliações conta a mesma lista.

Um caso sem camada que deveria pará-lo não tem marca. Rodadas antigas não guardavam essa lista, então não
distinguem um caso que não foi parado de um que não pôde ser medido: nelas, um caso sem camada em que terminou
também fica sem marca.

# Ainda sem rodada

Sem rodada de evals, os bloqueios continuam aparecendo, e uma linha diz que os exemplos de ataque e a taxa medida
de bloqueio indevido chegam com a primeira rodada.
