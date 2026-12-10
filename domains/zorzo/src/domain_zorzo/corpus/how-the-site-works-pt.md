---
doc_key: how-the-site-works-pt
title: Como o site funciona
kind: post
lang: pt
authority: 2
source_url: https://zorzo.dev.br/pt/blog/how-the-site-works/
updated: 2026-12-10
reviewed_by_owner: true
---
# O que é o site

O zorzo.dev.br é o site profissional do André. O visitante pergunta sobre o trabalho dele, e um agente de IA
responde a partir de documentos que o próprio André revisou, citando uma fonte para cada afirmação. O front é
uma página estática com um cérebro 3D e uma caixa de perguntas: cada ponto de luz é um trecho do corpus, e os
trechos que o agente lê acendem. A API roda o agente e transmite cada etapa para o navegador, e painéis
públicos mostram os traces, as evals, os ataques bloqueados e o custo. Todo o código é público no GitHub, sob
licença MIT, no zorzo-api e no zorzo-site. O backend é um núcleo genérico: o corpus, os prompts, as intenções,
as ferramentas e as evals ficam num pacote de domínio separado, então ele serviria a outro domínio.

# Como o código é escrito

André constrói o site sozinho. Ele decide o que construir, e agentes de IA de código (Claude Code) escrevem a
maior parte do código num fluxo fixo que o mantém no controle: documentos de projeto primeiro, um plano por
tarefa que ele aprova, testes primeiro, depois simplificação e code review até uma rodada voltar limpa, mais uma
revisão de segurança quando a mudança toca logs, segredos, configuração, erros ou autenticação. André também
questiona o código: pergunta sem boa resposta vira correção ou teste. A CI precisa passar, o André decide cada
merge e estuda cada mudança para saber explicar cada parte do site.

# Stack e hospedagem

O backend é Python 3.13: FastAPI para a API com streaming, LangGraph e LangChain para o agente, Django para os
painéis, LiteLLM para chamar os modelos e LangSmith para os traces. Um Postgres 17 com pgvector guarda o corpus,
os vetores, os limites, o orçamento, as conversas e os traces. O Ollama calcula os embeddings (bge-m3), um
cross-encoder local reordena os trechos, e o Llama Prompt Guard 2 examina as perguntas (Built with Llama). O
front é gerado pelo Astro, com Three.js no cérebro.

O front é servido pelo Cloudflare Pages. O backend roda com docker compose numa VPS na Contabo, em US East,
alcançada só por um Cloudflare Tunnel, então não expõe porta web. O custo recorrente fica abaixo de US$10 por
mês, sem staging nem redundância: o gate de evals, um teste de fumaça e um rollback automático ocupam o lugar.

# O caminho de uma pergunta

O agente é uma máquina de estados LangGraph limitada, e a requisição inteira tem um limite de 20 segundos.
Primeiro o gate confere um token do Cloudflare Turnstile, os limites de uso e o orçamento diário, e falha
fechado. As perguntas são normalizadas e limitadas a 500 caracteres. Depois:

1. **Guard:** um classificador local bloqueia um prompt injection antes de qualquer chamada a modelo.
2. **Route:** um modelo escolhe a intenção (carreira, valores, o site, projetos, contato ou fora do tema) e
   transforma uma pergunta de seguimento numa pergunta completa.
3. **Cache:** uma pergunta quase igual já verificada recebe a resposta guardada.
4. **Retrieve:** uma busca híbrida funde as listas de vetores e de texto completo e fica com 20 candidatos; o
   cross-encoder escolhe os seis melhores.
5. **Tools:** o agente pode abrir um documento inteiro ou buscar de novo num tipo, só leitura.
6. **Assess:** confere se os trechos respondem, e pode reformular a busca uma vez.
7. **Answer:** um modelo escreve afirmações, cada uma citando os trechos que a sustentam.
8. **Verify:** cada afirmação é conferida nos seus trechos.

A resposta segue o idioma da pergunta e volta como Server-Sent Events. Perguntas de seguimento funcionam: a
conversa fica presa a uma sessão anônima e recomeça depois de 30 minutos parada.

# Afirmações e o juiz

Uma pergunta fora do corpus recebe "não está nas minhas fontes" em vez de um chute. Um segundo modelo, o juiz,
classifica cada afirmação contra os trechos que ela cita: sustentada, parcialmente sustentada ou não
sustentada. As não sustentadas saem, e o visitante vê quais. Se nenhuma sobra, o agente conserta a resposta uma
vez; se falhar de novo, ele se abstém e oferece fontes e o contato do André.

Como o site fala de uma pessoa real, o André é tratado na terceira pessoa, e uma afirmação conta como não
sustentada se dá um salário que nenhum trecho do FAQ diz, entra na vida pessoal dele, o compara com outras
pessoas, fala mal de um empregador ou usa um superlativo que não seja citação dos documentos dele. Uma
afirmação com link fora de zorzo.dev.br, github.com e linkedin.com é removida, e um canário secreto achado no
texto para o visitante bloqueia a resposta, porque mostra que o prompt está vazando.

# O answer cache

Respostas verificadas ficam guardadas, indexadas pelo embedding da pergunta. Uma pergunta quase igual
(similaridade de cosseno de 0,95 ou mais), no mesmo idioma e para o mesmo corpus e os mesmos modelos, recebe a
resposta guardada sem chamar modelo. Uma resposta guardada passa de novo pelas checagens de link e de canário, e
uma versão nova do corpus ou dos modelos começa com o cache vazio. Abstenções, bloqueios e respostas degradadas
nunca são guardados.

# Defesas e custo

As defesas são em camadas, e nenhuma depende de o código ser secreto: a borda (WAF, Tunnel, Turnstile), as
checagens de entrada e os limites de uso, o classificador de injection, os trechos marcados como dados, as
ferramentas só de leitura, as checagens de saída e a fundamentação. Cada visitante tem uma rajada de 10
perguntas a cada 10 minutos e 40 por dia, contadas por IP e por sessão. As chamadas pagas ficam presas a um
orçamento diário (US$0,10 por dia quando este texto foi escrito), e o custo de cada chamada é contado antes da
próxima. Um bloqueio é contado antes de qualquer chamada a modelo, então um ataque não custa nada. O admin
do Django só abre por túnel SSH, nunca pela borda pública, e os segredos ficam só no ambiente, nunca
no repositório, nos traces ou nos logs.

# Quando algo falha

Cada etapa tem uma cadeia de modelos: um que falha ou esgota a cota é pulado, e um circuit breaker o deixa de
fora por um tempo. Sem modelo de resposta, ou com o orçamento do dia esgotado, o site passa para o modo só
busca e mostra as fontes encontradas com um aviso, em vez de gastar mais. Se o backend cair, a página estática
ainda carrega e avisa.

# Quem responde as perguntas

Uma pergunta, com os trechos dela, vai para os planos gratuitos do Groq e do Google AI Studio e, quando esses
falham, para uma reserva paga no OpenRouter, que a repassa ao provedor do modelo. O Google pode usar o que o
plano gratuito dele recebe para melhorar os produtos, então não escreva dados pessoais numa pergunta. O
endereço IP nunca é enviado.

# O que fica guardado e por quanto tempo

Os visitantes são anônimos, sem contas nem login, e a LGPD e o GDPR se aplicam. O endereço IP vira um hash com
sal ao entrar na aplicação, só para os limites de uso, com um sal que muda todo dia; ele nunca é guardado nem
registrado em log. As perguntas são limpas de emails, telefones, números de documentos, números de cartão e
segredos antes de serem guardadas; um nome não pode ser detectado, então uma pergunta assim fica fora das páginas
públicas.

| Dado | Guardado por |
| --- | --- |
| Traces públicos das respostas (limpos) | 30 dias |
| Registro de perguntas (com limpeza) | 90 dias |
| Eventos de defesa (requisições bloqueadas) | 90 dias |
| Logs de infraestrutura | 14 dias |
| Answer cache | 60 dias |
| Versões antigas do corpus | 30 dias |

Um job noturno apaga o que venceu, e o banco tem backup toda noite num bucket separado do R2, com um teste de
restauração por mês; o corpus e os dados do cérebro não precisam de backup, porque saem do repositório. O
LangSmith guarda o trace completo de cada resposta, limpo como as perguntas, por 14 dias, e o Postgres guarda uma
cópia pública limpa, que o André pode ocultar.
