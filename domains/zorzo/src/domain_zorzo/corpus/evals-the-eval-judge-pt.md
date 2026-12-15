---
doc_key: evals-the-eval-judge-pt
title: "Como o site é avaliado, parte 3: o juiz das evals"
kind: post
lang: pt
authority: 2
source_url: https://zorzo.dev.br/pt/blog/evals-the-eval-judge/
updated: 2026-12-09
reviewed_by_owner: true
series: Como o site é avaliado
part: 3
---
# Dois modelos que julgam

O site tem dois modelos que julgam, e eles fazem trabalhos diferentes. O juiz da resposta, que "Como o site
funciona" explica, confere cada afirmação contra os trechos que ela cita antes de um visitante vê-la: ele faz parte
do agente. O juiz das evals pontua as rodadas de avaliação: ele faz parte da régua, e nunca toca a resposta de um
visitante. Esta parte trata do juiz das evals.

# Os quatro julgamentos

O juiz das evals faz quatro julgamentos, cada um uma chamada por caso, com seu próprio prompt:

- **Fidelidade:** cada afirmação publicada é sustentada pelos trechos que cita?
- **Relevância da resposta:** cada afirmação trata da pergunta?
- **Relevância dos trechos:** cada trecho do topo é relevante para a pergunta?
- **Correção:** as afirmações trazem o fato esperado da carreira?

Só a fidelidade tem meta (parte 2). Os quatro prompts ficam em `zorzo-api/domains/zorzo/src/domain_zorzo/evals/prompts/`,
e fazem parte da versão do eval set, então mudar o jeito de perguntar ao juiz das evals gera um eval set novo
(parte 1).

# Um modelo fixo

O juiz das evals é um modelo fixo, definido na configuração das evals, sem fallback: uma cadeia trocaria a régua no
meio de uma rodada. Ele nunca é um modelo das cadeias de resposta, então nunca julga as próprias respostas.

E não usa nenhuma das cotas gratuitas de que as respostas aos visitantes dependem: uma cota dividida que acabasse
no meio de uma rodada deixaria casos sem nota, e a rodada teria gastado à toa a cota dos visitantes.

# Dá para confiar no juiz das evals?

Um juiz também precisa ser conferido. Antes de um juiz das evals ser adotado, os veredictos dele são comparados com
os rótulos do próprio André sobre uma amostra fixa de afirmações, trechos e fatos nas duas línguas, em
`zorzo-api/domains/zorzo/src/domain_zorzo/evals/judge_sample.yaml`. A concordância é a parte dos rótulos dele que os
veredictos acertam, e o juiz precisa concordar com pelo menos 90% dos rótulos de André. Cada rodada guardada
registra a concordância do juiz das evals que a pontuou.

# Uma mudança de cada vez

> Um juiz das evals novo e modelos novos nunca vão ao ar na mesma versão: se os dois mudassem, uma nota melhor não
> diria se o modelo ficou melhor ou se a régua ficou mais branda.

Por isso a ativação (parte 4) compara a rodada com aquela que pôs no ar a versão atual. Um juiz das evals novo
junto com uma configuração de modelos nova é recusado, e um juiz das evals novo sozinho só é aceito quando a
concordância dele chegou ao mínimo.

# Quando o juiz das evals falha

Se o juiz das evals falha num caso, ou a resposta dele não segue o formato esperado, o caso fica sem nota. Ele não
pôde ser medido: nenhuma métrica o conta, e a rodada o pergunta de novo, e só passa se poucos casos ficarem sem
medida (parte 5). Um caso que não pôde ser medido não é lido nem como resposta ruim nem como resposta boa
(parte 6).
