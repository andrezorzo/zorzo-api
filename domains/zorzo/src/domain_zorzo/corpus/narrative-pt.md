---
doc_key: narrative-pt
title: Narrativa de carreira
kind: narrative
lang: pt
authority: 3
source_url: https://zorzo.dev.br/?lang=pt#narrative
updated: 2026-12-17
reviewed_by_owner: true
---
# Narrativa de carreira

André de Castro Zorzo é engenheiro backend sênior e mora em Passo Fundo (RS). Ele resume o próprio trabalho como
construir sistemas que não podem cair: pipelines em tempo real, APIs serverless na AWS e a integração que deixa agentes
de IA usarem essas APIs. A carreira vai do primeiro emprego, em 2002, ao contrato mais recente, que terminou em novembro
de 2026, e desde 2006 ele trabalha remotamente, a maior parte para empresas dos Estados Unidos. Cerca de dez desses anos
foram construindo sistemas backend em Python.

## Começo em Porto Alegre (2002 a 2006)

O primeiro emprego, em 2002, foi no Governo do Estado do Rio Grande do Sul, em Porto Alegre, onde ele
desenvolveu em PHP o portal da intranet interna do estado e administrou os servidores Linux dele (SuSE,
com Samba, Apache e proxy).

De 2003 a 2006 trabalhou na InStrodi, na Grande Porto Alegre, com sistemas open source e proprietários.
Co-desenvolveu o Cyclos, plataforma open source para sistemas locais de troca (LETS) e gestão de moedas
comunitárias, com a primeira versão em PHP e a seguinte em Java, liderou o desenvolvimento completo do
sistema Punch Card da InStrodi em PHP/MySQL e manteve o QCMS, o CMS em PHP do
site da própria InStrodi.

## Dezoito anos na Alert Logic (2006 a 2024)

Em abril de 2006 entrou na Alert Logic a convite de um amigo, como desenvolvedor contratado remoto. A Alert
Logic é um dos maiores provedores de Managed Detection and Response (MDR), e o Security Operations Center
(SOC) dela, 24 horas por dia, protegia mais de 4.000 organizações. Um dos motivos para ele querer trabalhar
remoto para uma empresa americana era a chance de um dia se mudar para o exterior; essa mudança nunca
aconteceu, e ele seguiu trabalhando remotamente do Brasil.

Foi contratado como desenvolvedor o tempo todo, sem outro cargo oficial. Trabalhou em vários times, o maior
com cerca de 8 a 10 desenvolvedores. Não liderou times; foi mentor de alguns desenvolvedores quando eles
entraram na empresa. Nesses 18 anos passou de desenvolvedor full-stack em PHP a engenheiro backend Python, e
o trabalho foi mudando junto com a tecnologia:

- **Console do cliente, de 2006 a 2015:** construiu e manteve em PHP o console dos produtos Threat Manager
  e Log Manager, em que os clientes revisavam eventos de segurança, incidentes, logs e relatórios de
  compliance. Depois que a Alert Logic adquiriu a Critical Watch, em 2015, ajudou a integrá-la, trazendo as
  varreduras de vulnerabilidades e PCI dela para a plataforma e o console.
- **Ferramentas do SOC, de 2012 a 2016:** construiu aplicações web internas em PHP e AngularJS que os
  analistas do SOC usavam para monitorar e investigar incidentes.
- **Backend do SOC e nuvem, de 2016 a 2024:** depois da aquisição da Click Security, em 2016, ajudou a
  definir a migração das ferramentas do SOC de PHP para Python e, com o time, reconstruiu essas
  ferramentas em Python, dando aos analistas uma visão única dos incidentes de todos os produtos e
  clientes.

O HUD é o trabalho mais dele nessa última fase. Ele o criou do zero, sozinho: um painel de incidentes em
tempo real projetado na sala do SOC, com o
Redis como armazenamento principal para dezenas de analistas consultarem dados ao vivo sem
sobrecarregar os bancos de dados nem aumentar os custos na AWS. Depois migrou o HUD de EC2 para ECS. Também
construiu o suporte a um datacenter separado no Reino Unido, exigido por compliance, para os analistas
manterem visibilidade total mesmo se o datacenter dos EUA caísse, e assumiu um pipeline ETL de correlação
de ameaças cujo desenvolvedor original tinha saído da empresa: refez partes importantes, entregou sozinho e
o manteve por anos. Ele alimentava o Elasticsearch para os analistas enxergarem uma mesma ameaça atingindo
vários clientes ao mesmo tempo.

## Ferramentas de conhecimento zero na Aleo (2024 a 2025)

De abril de 2024 a março de 2025 teve um contrato remoto com a Aleo Network Foundation, construindo ferramentas para a
Aleo Network, um protocolo Layer 1 de criptografia de conhecimento zero. O time tinha quatro pessoas e ele era o único
desenvolvedor; os outros eram de DevOps e um gerente. Construiu em Python um pipeline, rodando em cron jobs, que
coletava dados on-chain por polling e os armazenava no PostgreSQL; o explorador da blockchain inteiro sobre esses dados,
com uma API REST em FastAPI e PostgreSQL e uma interface web em React feita com assistência de IA (Cursor); e
ferramentas internas de monitoramento da rede. Em paralelo, manteve um contrato de meio período com a Titan Shark
Technology Group.

## Um backend SaaS na Titan Shark (2024 a 2026)

De março de 2024 a novembro de 2026 foi Senior Software Engineer na Titan Shark Technology Group, num contrato remoto.
Começou depois da Alert Logic como um contrato de meio período, de 20 a 30 horas por mês, que ele manteve durante o
contrato com a Aleo, e passou a tempo integral em abril de 2025, quando o contrato da Aleo terminou. O produto é um
construtor de sites e CMS SaaS em estágio inicial, em que qualquer pessoa publica um site sem programar. Num time de
três desenvolvedores, trabalhando em 8 repositórios de produção, desenhou sozinho a infraestrutura na AWS e construiu a
base do backend: uma API serverless e multi-tenant em Python no AWS Lambda, com autenticação Cognito e controle de
acesso por usuário. Também sozinho, construiu o pipeline que faz o build e o deploy dos sites dos clientes com Astro no
AWS CodeBuild, e um servidor MCP, em produção, que permite a agentes de IA editar e publicar sites. Automatizou o
onboarding dos clientes, de modo que, depois de um pagamento no Stripe, a plataforma provisiona sozinha hospedagem, CDN,
DNS e TLS. Também liderou os code reviews do time e foi mentor de engenheiros juniores. Trabalhando com o Claude Code,
muitas vezes em várias sessões em paralelo com git worktrees, a produção dele cresceu várias vezes sem perder qualidade.
O contrato terminou em 30 de novembro de 2026, e ele está disponível para um novo.

## IA em produção, e o que ele estuda

O trabalho dele com IA roda em produção. Na Titan Shark construiu sozinho, e colocou em produção, um servidor MCP que
permite a agentes de IA editar e publicar os sites dos clientes. Este site é outro exemplo: um agente de IA construído
por ele que responde perguntas sobre o trabalho dele a partir de documentos que ele revisou, citando uma fonte para cada
afirmação, com um eval set que toda nova versão do corpus precisa passar antes de ir ao ar e painéis públicos com os
traces, as evals e os custos. Ele o constrói com agentes de IA de código (Claude Code), num fluxo fixo que o mantém no
controle: documentos de projeto primeiro, um plano por tarefa que ele aprova, testes primeiro e um ciclo de revisão
antes de cada merge.

Ele segue estudando a área: Tecnólogo em Inteligência Artificial e Machine Learning na UNIASSELVI (de maio de 2026 ao
fim de 2028) e uma pós-graduação (especialização) em Engenharia de Software com IA na Full Cycle Tech (de agosto de 2026
a agosto de 2027), os dois em andamento. O interesse dele por IA começou anos atrás, com o básico de redes neurais, e o
objetivo dele é se tornar um arquiteto de IA.

## Projetos pessoais

Os projetos pessoais seguem a mesma linha. O prosa é uma busca semântica em PDFs técnicos, em estágio
inicial e pública no GitHub, que responde com a seção e a página exatas. Este site, zorzo.dev.br, é ele
mesmo um agente de IA com RAG que responde perguntas sobre o trabalho dele a partir de fontes revisadas, com
o código público no GitHub. O Battle of the Bits (botb.run) é um jogo de combate de robôs no navegador que
ele constrói sozinho, realizando um desejo antigo de fazer um jogo. Ele também construiu, com
desenvolvimento assistido por IA, o ArtesCalc, um sistema de orçamentos usado todos os dias por um ateliê
de macramê familiar.
