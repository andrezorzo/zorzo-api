---
doc_key: evals-reading-the-evals-page-pt
title: "Como o site é avaliado, parte 6: como ler a página de evals"
kind: post
lang: pt
authority: 2
source_url: https://zorzo.dev.br/pt/blog/evals-reading-the-evals-page/
updated: 2026-12-23
reviewed_by_owner: true
series: Como o site é avaliado
part: 6
---
# A rodada atual

A página de evals, `/dash/evals`, abre com a rodada atual: a rodada de pré-lançamento que pôs no ar a versão do
corpus atual. Uma rodada mais nova da mesma versão que não está ligada a ela não é a atual. O cabeçalho dá a data
da rodada, a versão do corpus, uma forma curta da versão dos modelos, o veredicto e quantos casos não puderam ser
medidos.

Quando essa rodada é uma rodada curta (parte 5), o cabeçalho diz isso, com quantos casos do eval set ela
fez.

# As métricas

Abaixo do cabeçalho vêm as métricas, separadas por camada (parte 2) e por língua. Cada linha dá o nome da métrica,
uma frase simples dizendo o que ela mede, um link para a definição, o valor, a meta ("sem meta" quando não tem), o
veredicto e o `n`, o número de casos que ela contou.

Os valores aparecem exatamente como a rodada os guardou, nunca recalculados. Os nomes e as frases das métricas vêm
do catálogo da própria página, em `zorzo-api/apps/dashboard/pages/eval_catalog.py`.

# Um caso que não pôde ser medido

A rodada decide uma vez se um caso não pôde ser medido (parte 5), e toda página lê essa decisão. Um caso assim não
entra no `n` de nenhuma métrica e não traz motivo de erro de julgamento, já que nada foi medido; o cabeçalho o
conta, e Falhas ainda o lista, com o motivo de não ter sido medido.

A página de defesas, `/dash/defenses`, lê a mesma lista e marca um ataque assim como "não pôde ser medido" em vez
de dizer onde ele parou. Numa rodada antiga, guardada antes de essa lista existir, um ataque que não terminou em
nenhuma camada fica sem marca; um ataque sem camada esperada também fica.

# Resultados ao vivo

Depois dos resultados atuais vem o bloco de resultados ao vivo: a rodada noturna mais recente (parte 5), incluindo
a rodada completa semanal, qualquer que seja a versão do corpus, com o mesmo cabeçalho e uma frase sobre o que cada
tipo de rodada faz. Ele mostra só as métricas com meta, já que números sem meta sobre um subconjunto pequeno
pareceriam medições que não são.

Uma métrica que perdeu a meta aparece como reprovada, com a data da rodada como a data em que a queda foi
detectada. Um aviso aparece quando a rodada noturna mais recente está velha demais, para que números desatualizados
não passem por atuais.

# A tendência

A tendência entre versões tem um gráfico por métrica com meta, com uma linha em inglês e uma em português sobre
toda rodada de pré-lançamento guardada, em ordem, e a meta como uma linha. Uma rodada é marcada no ar quando uma
versão foi ao ar com ela, e bloqueada quando reprovou. Uma rodada curta nunca é um ponto: ela faz só parte do
conjunto, então seus números não se comparam com os de uma rodada completa.

Uma rodada sem valor numa língua deixa um vão, não um zero. Uma lista numerada sob os gráficos dá a data, a versão
do corpus e a versão dos modelos de cada rodada.

# Falhas e resultados que mudaram

Falhas lista cada caso reprovado da rodada atual, por dataset, com a camada, a pergunta, o resultado esperado, a
resposta e o motivo. Resultados que mudaram lista cada caso cujo veredicto mudou desde a rodada da versão anterior
no ar, completa ou curta, com os dois lados. Duas exceções: um fato da carreira nunca mostra a resposta esperada
nem a resposta, e uma pergunta que André marcou como fora das páginas públicas, em `public_view`, mostra um texto
no lugar dela.

# Datasets e LangSmith

A tabela de conjuntos de teste dá cada dataset (parte 1) com o que ele cobre, o número de casos na rodada atual e
um link para o arquivo dele no repositório público. A última seção mostra os números do LangSmith: toda resposta
também gera um trace no LangSmith, a ferramenta de observabilidade da LangChain, e a página mostra a contagem de
traces, a latência mediana e p99 e a taxa de erro, com a hora em que foram puxados.

# Antes da primeira rodada

Sem versão no ar, ou sem rodada para ela, a página diz que ainda não há resultados e lista os datasets mesmo
assim. Se há rodadas guardadas, a tendência ainda as mostra, e a página diz que nenhuma delas é da versão no ar.
