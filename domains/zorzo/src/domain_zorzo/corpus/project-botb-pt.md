---
doc_key: project-botb-pt
title: Battle of the Bits — jogo de combate de robôs no navegador
kind: project_doc
lang: pt
authority: 2
source_url: https://github.com/battle-of-the-bits
updated: 2026-11-28
reviewed_by_owner: false
---
# Battle of the Bits — jogo de combate de robôs no navegador

O Battle of the Bits é um projeto pessoal do André: um jogo gratuito de combate de robôs em 3D que roda no
navegador, sem download e sem precisar de conta, no ar em botb.run. O jogador configura um robô, assiste a
dois robôs autônomos lutando numa arena 3D e exporta o clipe da batalha para compartilhar. O jogo está em
inglês, português e espanhol. O código-fonte é fechado; uma organização pública no GitHub
(github.com/battle-of-the-bits) apresenta o jogo e recebe relatos de bugs e ideias.

## Como se joga

- **Três tipos de robô:** Hammerbot (golpes de alto impacto), Spinner (lâmina giroscópica) e Flipper
  (lançamento hidráulico).
- **Personalização:** quatro atributos em sliders (blindagem, potência, velocidade e bateria) dentro de um
  orçamento de montagem comum, um estilo de luta (Aggressive, Balanced ou Counter) e oito cores. Até
  cinco robôs podem ser salvos no perfil e reaproveitados em outras batalhas.
- **Exportação do clipe:** a batalha é gravada no próprio navegador, com a cena 3D e o HUD (nomes, barras de
  vida, faixa do vencedor) num só vídeo, pronto para compartilhar. O clipe exportado é a mecânica principal
  do jogo.

## Modos

- **IA contra IA:** configure os dois robôs, assista à batalha e exporte o clipe.
- **Humano contra IA:** o jogador controla o Robô A com WASD ou as setas.
- **VS Friend:** compartilhe o link de uma sala; cada jogador monta o seu robô e a batalha acontece ao
  vivo.
- **Arena ao Vivo:** um anfitrião abre uma arena e compartilha o código ou o link, o público entra pelos
  próprios aparelhos e as batalhas acontecem uma depois da outra contra um campeão, com placar ao vivo.

## Tecnologia, em resumo

O front-end é JavaScript puro com Three.js, sem framework e sem etapa de build. O backend roda na
Cloudflare: Pages e Workers na borda, um banco D1 (SQLite) com usuários, robôs e histórico de batalhas,
Durable Objects para as salas ao vivo por WebSocket, e login com Google. As batalhas são determinísticas: a
mesma batalha se desenrola igual em qualquer navegador e sistema operacional. O jogo é um PWA, instalável
no Android e no iOS e jogável offline depois do primeiro acesso, e uma suíte Playwright o testa em sete
tamanhos de tela, de um celular pequeno ao Full HD.

## Status

O jogo está no ar em botb.run. É um projeto de fim de semana, "built on weekends, shipped when it feels
right" (feito nos fins de semana, lançado quando parece pronto), nas palavras da página pública. Recursos
listados lá como planejados: arenas públicas em que qualquer pessoa desafia um robô publicado, ranking
global, robôs desbloqueados por vitórias ranqueadas, robôs programáveis com comportamento escrito em
JavaScript e, a longo prazo, multiplayer online ranqueado.
