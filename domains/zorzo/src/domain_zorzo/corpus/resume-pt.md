---
doc_key: resume-pt
title: Currículo — André de Castro Zorzo
kind: resume
lang: pt
authority: 3
source_url: https://zorzo.dev.br/andre-zorzo-resume.pdf
updated: 2026-11-28
reviewed_by_owner: false
---
# Currículo — André de Castro Zorzo

Engenheiro backend sênior | Python, AWS e integração com IA. Mora em Passo Fundo, Rio Grande do Sul.

## Resumo

André é engenheiro backend sênior, com mais de 20 anos de experiência, a maior parte trabalhando
remotamente para empresas dos Estados Unidos, e cerca de dez anos construindo sistemas backend em Python.
Passou 18 anos na Alert Logic, um dos maiores provedores de Managed Detection and Response (MDR), construindo
os sistemas por trás de um Security Operations Center (SOC) 24/7 que protegia mais de 4.000 organizações.
Mais recentemente construiu a base do backend de uma plataforma SaaS multi-tenant na AWS serverless,
incluindo um servidor MCP em produção que permite a assistentes de IA editar os sites dos clientes.
Trabalhando com o Claude Code em escala, a produção dele cresceu várias vezes sem perder qualidade. Cursa
uma graduação em IA e Machine Learning e uma pós-graduação (especialização) em Engenharia de Software com IA.

## Competências

- **Linguagens e frameworks:** Python, FastAPI, Tornado, TypeScript, JavaScript, React, Astro, PHP.
- **AWS:** Lambda (imagens de contêiner, layers, Lambda@Edge), API Gateway, DynamoDB, S3, CloudFront,
  Route 53, Certificate Manager, Cognito, SES, SQS, SNS, EventBridge, Kinesis, EC2, ECS, ElastiCache,
  CloudWatch, IAM, Secrets Manager.
- **Infraestrutura e CI/CD:** CloudFormation, SAM, AWS CDK, CodeBuild, ECR, Docker, GitHub Actions.
- **Dados:** PostgreSQL, MySQL, DynamoDB, Redis, Elasticsearch, Kibana, pipelines ETL.
- **Testes:** pytest, Vitest, React Testing Library, Playwright.
- **IA:** Model Context Protocol (MCP), integrações com LLMs, Claude Code, Cursor, desenvolvimento agêntico
  em paralelo.
- **Integrações e segurança:** cobrança e webhooks do Stripe, PostHog, Cognito com login social, OAuth2,
  controle de acesso multi-tenant, proteção contra SSRF.
- **Idiomas:** português (nativo), inglês (C1).

## Experiência: Titan Shark Technology Group Inc

Senior Software Engineer, contrato remoto, de março de 2024 a novembro de 2026 (algumas horas por semana até
março de 2025, em tempo integral desde abril de 2025).

Engenheiro backend de um construtor de sites e CMS SaaS em estágio inicial, em que o usuário cria e publica
sites sem programar, num time de três desenvolvedores. Trabalhou em 8 repositórios de produção, num pipeline
que publicava em produção várias vezes por sprint.

- **Base da plataforma:** construiu a base do backend da plataforma, uma API serverless e multi-tenant em
  Python no AWS Lambda, com autenticação Cognito e controle de acesso por usuário.
- **Onboarding self-service:** automatizou um processo de configuração manual, feito cliente a cliente.
  Depois de um pagamento no Stripe, a plataforma provisiona sozinha hospedagem, CDN, DNS e TLS, e o cliente
  só precisa apontar o próprio domínio para ela.
- **Acesso de agentes de IA (MCP):** colocou em produção um servidor MCP que permite a agentes de IA editar
  e publicar sites, com acesso em níveis que separa a edição dos deploys em produção.
- **Uploads de agentes:** corrigiu uploads de agentes de IA que falhavam ou chegavam corrompidos, trocando a
  transferência em base64 por URLs pré-assinadas do S3, de escopo restrito e vida curta.
- **Produtividade assistida por IA:** usou o Claude Code intensamente; depois que o time o adotou, a
  produção dele cresceu várias vezes sem perder qualidade, sem aumento de mudanças revertidas.
- **Desenvolvimento agêntico em paralelo:** roda várias sessões do Claude Code em paralelo com git
  worktrees, dividindo o trabalho entre implementação e revisão.
- **Code review e mentoria:** liderou os code reviews do time e foi mentor de engenheiros juniores.

Principais tecnologias: Python, AWS serverless, CloudFormation, SAM, CDK, CodeBuild, Docker, GitHub Actions,
DynamoDB, Cognito, Stripe, PostHog, MCP, Claude Code, pytest, Playwright, React, Astro.

## Experiência: Aleo Network Foundation

Software Developer, contrato remoto, de abril de 2024 a março de 2025.

Construiu ferramentas para a Aleo Network, um protocolo Layer 1 de criptografia de conhecimento zero
(zero-knowledge), num time pequeno, totalmente remoto, num ambiente open source: um time de quatro pessoas
em que André era o único desenvolvedor (os outros eram de DevOps e um gerente).

- **Ingestão de dados:** desenvolveu em Python um pipeline por polling que coletava dados on-chain em
  intervalos regulares e os armazenava no PostgreSQL.
- **Explorador da blockchain:** construiu a API REST do explorador com FastAPI e PostgreSQL, além de uma
  interface web em React feita com assistência de IA (Cursor), expondo dados da rede e dos blocos para
  usuários internos e externos.
- **Monitoramento:** desenvolveu ferramentas internas de monitoramento da rede, usadas pelo time principal.

Principais tecnologias: Python, FastAPI, PostgreSQL, APIs REST, React, Cursor.

## Experiência: Alert Logic

Software Developer, contrato remoto, de abril de 2006 a abril de 2024 (18 anos).

Foram 18 anos em um dos maiores provedores de Managed Detection and Response (MDR), passando de
desenvolvedor full-stack em PHP a engenheiro backend Python, construindo produtos para os clientes e os
sistemas internos críticos do SOC 24/7. Foi contratado como desenvolvedor, sem outro cargo oficial.
Trabalhou em vários times, o maior com cerca de 8 a 10 desenvolvedores; não liderou times e foi mentor de
alguns desenvolvedores quando eles entraram na Alert Logic.

### Console do cliente (PHP, de 2006 a 2015)

- **Console do cliente:** construiu e manteve o console dos produtos Threat Manager e Log Manager, em que
  os clientes revisavam eventos de segurança, incidentes, logs e relatórios de compliance.
- **Integração da Critical Watch:** fez parte do time que integrou a Critical Watch depois da aquisição, em
  2015, trazendo os dados de varredura de vulnerabilidades dela para a plataforma e ampliando o console para
  os clientes configurarem e revisarem varreduras PCI e de vulnerabilidades.

### Ferramentas do SOC (PHP, AngularJS, de cerca de 2012 a 2016)

- **Ferramentas dos analistas:** construiu e manteve aplicações web internas que apoiavam os analistas do
  SOC no monitoramento e na investigação de incidentes de toda a base de clientes.

### Backend do SOC e nuvem (Python, AWS, de 2016 a 2024)

- **Integração da Click Security:** depois da aquisição da Click Security, em 2016, ajudou a definir a
  migração das ferramentas do SOC de PHP para Python, integradas à plataforma que a Click Security estava
  construindo.
- **Ferramentas do SOC em Python:** reconstruiu em Python as ferramentas do SOC, dando aos analistas uma
  visão única dos incidentes de todos os produtos e clientes.
- **HUD de incidentes em tempo real:** criou o HUD do zero, sozinho, como único desenvolvedor: o painel de
  incidentes em tempo real projetado na sala de operações do SOC, que agregava dezenas de incidentes por
  minuto. Usou o Redis como armazenamento principal para dezenas de analistas consultarem dados ao vivo ao
  mesmo tempo sem sobrecarregar os bancos de dados nem aumentar os custos na AWS, e depois migrou o HUD de
  EC2 para ECS.
- **Multi-datacenter e compliance:** construiu o suporte a um datacenter separado no Reino Unido, exigido
  por compliance, para os analistas manterem visibilidade total mesmo se o datacenter dos EUA caísse.
- **ETL de correlação de ameaças:** assumiu um pipeline ETL em andamento quando o desenvolvedor original
  saiu da empresa, refez partes importantes, entregou sozinho e o manteve por anos, alimentando o
  Elasticsearch para os analistas enxergarem ameaças que atingiam vários clientes ao mesmo tempo.

Principais tecnologias: Python, Tornado, Redis, AWS (EC2, ECS, Lambda, Kinesis, SQS, S3, DynamoDB),
Elasticsearch, Kibana, PHP, AngularJS, Perl, MySQL.

## Experiência: InStrodi

Software Developer, de abril de 2003 a março de 2006, Grande Porto Alegre.

- **Open source e produtos:** co-desenvolveu o Cyclos, plataforma open source em Java para sistemas de
  moeda comunitária, liderou o desenvolvimento de um sistema de ponto (punch card) em PHP e MySQL e manteve
  um CMS usado em sites de clientes.

## Experiência: Governo do Estado do RS

Software Developer, de março a dezembro de 2002, Porto Alegre. O primeiro emprego dele.

- **Intranet e infraestrutura:** desenvolveu em PHP o portal da intranet do governo do estado do Rio Grande
  do Sul e administrou os servidores Linux dele.

## Projeto pessoal: sistema de orçamentos para um ateliê de macramê

Construiu, com desenvolvimento assistido por IA, um sistema para cadastrar itens, produtos e orçamentos,
usado todos os dias para calcular os orçamentos dos clientes do ateliê de macramê da esposa dele. Revisou a
segurança do sistema e aplicou row-level security (RLS) do PostgreSQL para proteger os dados de cada
usuário. Pode ser instalado em celulares e computadores como PWA.

Principais tecnologias: React 19, TypeScript, Vite, Tailwind CSS, Supabase (Auth, PostgreSQL, RLS), PWA.

## Formação

- **UNIASSELVI:** Tecnólogo em Inteligência Artificial e Machine Learning, de maio de 2026 ao fim de 2028,
  em andamento.
- **Full Cycle:** Pós-graduação (especialização) em Engenharia de Software com IA, de agosto de 2026 a
  agosto de 2027, em andamento.

## Contato

LinkedIn (linkedin.com/in/andrezorzo), GitHub (github.com/andrezorzo), e-mail (andre_zorzo@yahoo.com) e
Instagram (@zorzo.dev.br).
