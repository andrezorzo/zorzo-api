---
doc_key: understanding-the-code-site-pt
title: "Entendendo o código, parte 3: o zorzo-site, a frente"
kind: post
lang: pt
authority: 2
source_url: https://zorzo.dev.br/pt/blog/understanding-the-code-site/
updated: 2026-12-10
reviewed_by_owner: true
series: Entendendo o código
part: 3
---
# Um build estático

O zorzo-site é um site estático gerado pelo Astro, configurado em `zorzo-site/astro.config.mjs`, sem servidor
próprio (ADR 0021). Cada página existe uma vez por idioma, inglês na raiz e português sob /pt/.

Os arquivos de página em `zorzo-site/src/pages/` são entradas finas, uma por idioma, e os corpos das páginas ficam
em `zorzo-site/src/components/`; o texto das páginas fica em `zorzo-site/src/i18n/`, e um layout,
`zorzo-site/src/layouts/Base.astro`, escreve as alternativas de idioma e registra o commit do zorzo-api que o build
leu.

A única tipografia, JetBrains Mono, é servida de `zorzo-site/public/assets/fonts/`. O build lê o próprio zorzo-api,
nunca uma cópia: `zorzo-site/src/lib/zorzo-api.mjs` acha um checkout por `ZORZO_API_DIR` e lê só a pasta do
domínio, para os hosts de link permitidos, o FAQ, a narrativa e os posts.

Uma mudança no corpus mergeada no zorzo-api dispara um build do site, então as páginas acompanham o corpus sem
mudança aqui. O front e o backend ficam em dois repositórios (ADR 0010), e a parte 1 cobre o zorzo-api.

# Conteúdo do corpus, e o blog

O blog tem duas fontes. As rodadas de eval de modelos ficam em `zorzo-site/src/content/rounds/`, uma pasta por
rodada com os arquivos de resultado e o texto.

Os posts do corpus, esta série inclusive, são os arquivos do corpus do zorzo-api do tipo `post`, escolhidos pelo
front matter: `corpusPosts` em `zorzo-site/src/content.config.ts:338` é a coleção deles, e as checagens dela
recusam um post que o dono não revisou, um sem o outro idioma ou uma série quebrada, então o build falha dizendo o
arquivo.

As regras de Markdown são plugins remark em `zorzo-site/src/markdown/`:

- nada de HTML cru,
- nenhum link fora dos hosts permitidos,
- e títulos rebaixados sob os da página.

`zorzo-site/src/lib/blog.mjs` transforma as rodadas e os posts nas páginas do blog, cada série na ordem das partes,
e os componentes do blog as desenham, com a navegação da série num componente próprio.

# Boot e dados

`zorzo-site/src/scripts/main.js` inicia a página: a introdução, depois os dados publicados, depois o cérebro quando
o navegador consegue rodá-lo. Os dados vêm do backend, não do build: `loadPublished` em
`zorzo-site/src/scripts/data/published.js:35` lê o manifesto que o ingest publica e a pasta do corpus que ele
indica, então uma versão nova do corpus chega ao cérebro sem build do site.

O cliente da API, `ask` em `zorzo-site/src/scripts/data/api.js`, manda a pergunta com `fetch` e lê o stream com um
leitor de Server-Sent Events próprio e pequeno, `read` em `zorzo-site/src/scripts/data/api.js:83`: os dois tipos de
fim de linha, comentários de heartbeat ignorados, um frame partido entre pedaços da rede emendado de volta. O
formato tem poucas linhas, então nenhuma biblioteca.

Cada frame vira um evento que a interface desenha, uma falha sai como um erro com um tipo que a interface
transforma em mensagem, e o id da conversa fica no session storage.

# O cérebro

O cérebro 3D fica em `zorzo-site/src/scripts/scene/`, desenhado com o Three.js copiado para dentro do site, então
nenhuma requisição vai a uma CDN. A região de cada chunk vem do tipo do documento, `REGION` em
`zorzo-site/src/scripts/scene/layout.js:7`:

- currículo, narrativa e FAQ no lobo frontal,
- projetos e repositórios no temporal,
- documentos do site no parietal,
- posts no occipital.

`placeChunks` em `zorzo-site/src/scripts/scene/layout.js:30` dá aos chunks de uma região os pontos dela em ordem
angular, então chunks de sentido próximo ficam próximos na superfície. A superfície é
`zorzo-site/public/assets/data/brain.json`, construída a partir de uma malha 3D, e
`zorzo-site/public/assets/data/entities.json` lista as empresas, tecnologias e projetos que acendem quando citados.

Sem WebGL, ou com movimento reduzido, uma imagem parada substitui o cérebro e o resto funciona igual. O modelo do
cérebro deriva de "Brain Model", de Nevit Dilmen (NIH 3D), sob CC BY-SA 4.0.

# A interface

A interface fica em `zorzo-site/src/scripts/ui/`. `startAsk` em `zorzo-site/src/scripts/ui/ask.js:25` cuida da
caixa de perguntas:

- as perguntas de exemplo,
- a lista de etapas desenhada a partir dos eventos do stream,
- e o painel de resposta, que desenha cada afirmação verificada com suas citações e abre um trecho citado do corpus
  publicado.

> Todo texto do stream entra na página como texto, nunca como HTML.

Os outros módulos mostram a saúde do backend (online, degradado ou offline), a introdução e os cards de navegação,
e buscam o token do Turnstile no primeiro uso da caixa. `zorzo-site/src/scripts/i18n.js` guarda o texto que os
scripts desenham, no idioma da página. A interface funciona igual quando o cérebro não está.

# A borda

O site é servido pelo Cloudflare Pages, e uma só origem leva as páginas, a API, o dashboard e os dados publicados
(ADR 0019). `zorzo-site/public/_routes.json` é a lista escrita à mão dos prefixos que rodam código, /api/, /dash/ e
/data/, cada um com uma entrada de uma linha em `zorzo-site/functions/` que importa a lógica de `zorzo-site/edge/`.

Qualquer outro caminho é um arquivo estático e não roda nada. Enquanto o backend não está ligado, os três respondem
por `unwired` em `zorzo-site/edge/unwired.js:7`, um 503 que o front lê como offline; o backend vai ficar atrás de
um Cloudflare Tunnel (ADR 0018).

`zorzo-site/wrangler.toml` guarda a configuração de runtime da função, a mesma em produção e nos testes, tudo no
plano gratuito da Cloudflare (ADR 0020).

# Ferramentas e testes

`zorzo-site/tools/` guarda os scripts que constroem os dados do cérebro e a imagem parada, gravam streams de teste
da API real, servem o site construído localmente com a API e o dashboard atrás de uma só origem, e buscam a pasta
do domínio do zorzo-api para a CI.

`zorzo-site/tests/` tem três tipos de teste:

- testes de build que rodam o Astro sobre conteúdo de fixture e esperam que cada recusa diga o arquivo,
- testes de navegador com Playwright contra streams gravados e os dados publicados do corpus de teste,
- e testes da borda que rodam as funções no runtime local do Pages.

Cada stream gravado é conferido contra uma cópia do schema de stream do zorzo-api, que o gravador de streams
atualiza.
