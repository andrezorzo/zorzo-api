---
doc_key: evals-the-activation-gate-pt
title: "Como o site é avaliado, parte 4: de um corpus novo ao site no ar, o gate de ativação"
kind: post
lang: pt
authority: 2
source_url: https://zorzo.dev.br/pt/blog/evals-the-activation-gate/
updated: 2026-12-23
reviewed_by_owner: true
series: Como o site é avaliado
part: 4
---
# O corpus

O agente responde só a partir do corpus: documentos em Markdown que André escreveu ou revisou, cada um com um front
matter que dá a chave, o título, o tipo (como currículo, narrativa de carreira, FAQ, projeto ou post), a língua, a
autoridade e a marca de revisão. Todo documento existe em inglês e em português. Eles ficam em
`zorzo-api/domains/zorzo/src/domain_zorzo/corpus/`, e os posts do corpus neste blog, esta série inclusive, vêm
dessa pasta.

# O ingest

O ingest transforma essa pasta numa versão nova do corpus. Ele confere a pasta inteira antes de qualquer embedding
ou escrita: um documento sem a marca de revisado por André, com front matter inválido ou uma imagem, ou com um
segredo (achado pelo gitleaks) ou dado pessoal como um email ou um telefone, fora os contatos públicos dele,
reprova a execução.

Senão, ele divide cada documento pelos títulos em chunks de cerca de 400 tokens, gera os embeddings e os grava na
versão nova, que começa como candidata: guardada, mas nunca servida.

# Ativação

> Uma candidata só vira a versão no ar com uma rodada de pré-lançamento aprovada (parte 5) dessa mesma versão.

Numa mudança pequena, essa rodada pode ser uma rodada curta (parte 5): os casos que a mudança pode afetar, mais uma
base fixa e uma varredura da busca contra a versão no ar.

A rodada também precisa ter sido feita em produção, com a configuração de modelos que vai ao ar e o eval set que o
repositório guarda, e precisa ser a rodada guardada mais recente da versão, então uma rodada reprovada mais nova
anula uma aprovação mais antiga. Qualquer outra rodada recusa a ativação, diz o motivo e deixa a versão como
candidata.

Uma rodada curta é checada de novo na ativação, contra a versão no ar naquele momento, que pode ter mudado desde a
rodada: a mudança ainda precisa ser pequena o bastante, a rodada precisa ter feito todo caso que a regra escolhe
agora, e a varredura precisa ter comparado a candidata com essa mesma versão no ar. Senão, a recusa diz o que
falta, e é preciso uma rodada completa.

A checagem é `activation_refusal` em `zorzo-api/packages/core/src/rag_core/ingest/pipeline.py:241`. A ativação em
si é uma transação do banco, então há exatamente uma versão no ar a cada momento, e uma candidata rejeitada nunca
serve.

# Depois da ativação

Quando uma versão vai ao ar, o ingest publica os dados de que o front precisa, cada chunk com seu lugar no cérebro
3D, no R2, num caminho nomeado pelo conteúdo, para que o cérebro acenda os mesmos trechos que a API serve sem um
build do site. Cada resposta registra a versão do corpus e a versão dos modelos de onde veio, então qualquer
mudança pode ser ligada às respostas que afetou.

# Mudanças fora do corpus

Uma mudança nos prompts, nos modelos ou na busca ganha uma rodada completa de evals feita por André antes do merge.
Não há rodada de evals a cada pull request: ela gastaria o crédito de modelos a cada push. As checagens de um pull
request rodam os testes contra fakes, que não gastam nada, e o gate das evals roda onde uma versão vai ao ar, na
ativação, e toda noite e toda semana no site no ar (parte 5).
