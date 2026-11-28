---
doc_key: narrative-pt
title: Narrativa de carreira
kind: narrative
lang: pt
authority: 3
source_url: https://zorzo.dev.br/dash/sources#narrative-pt
updated: 2026-11-28
reviewed_by_owner: false
---
# Narrativa de carreira

André de Castro Zorzo é engenheiro backend sênior e mora em Passo Fundo (RS). Ele resume o próprio
trabalho como construir sistemas que não podem cair: pipelines em tempo real, APIs serverless na AWS e a
integração que deixa agentes de IA usarem essas APIs. São mais de 20 anos de carreira, do primeiro emprego
em 2002 até hoje, e desde 2006 ele trabalha remotamente com times dos Estados Unidos.

## Começo em Porto Alegre (2002 a 2006)

O primeiro emprego, em 2002, foi no Governo do Estado do Rio Grande do Sul, em Porto Alegre. Lá ele
desenvolveu em PHP o portal da intranet do estado e cuidou dos servidores Linux em que o portal rodava
(SuSE, com Samba, Apache e proxy), além de dar suporte de TI em Windows e Office.

De 2003 a 2006 trabalhou na InStrodi, na Grande Porto Alegre, com sistemas open source e proprietários em
Java e PHP. Co-desenvolveu o Cyclos, plataforma open source em Java para sistemas locais de troca e moedas
comunitárias, liderou o desenvolvimento completo do sistema Punch Card da InStrodi em PHP/MySQL e manteve o
QCMS, um CMS usado em vários sites de clientes.

## Dezoito anos na Alert Logic (2006 a 2024)

Em abril de 2006 entrou na Alert Logic, provedora de Managed Detection and Response (MDR) cujo Security
Operations Center (SOC), 24 horas por dia, protege mais de 4.000 organizações. Foi também o começo do
trabalho remoto com times americanos. Ficou 18 anos, e o trabalho foi mudando junto com a tecnologia:

- **Full-stack, de 2006 a cerca de 2012:** construiu e manteve em PHP o console dos clientes dos produtos
  Threat Manager e Log Manager, onde eles revisavam eventos de segurança, incidentes, logs e relatórios de
  compliance, e trouxe para a plataforma os dados de varredura da Critical Watch, empresa que a Alert Logic
  adquiriu.
- **Ferramentas do SOC, de cerca de 2012 a 2016:** passou para as aplicações web internas que os analistas
  do SOC usavam para monitorar e investigar incidentes de toda a base de clientes, em PHP e AngularJS.
- **Backend e nuvem, de cerca de 2016 a 2024:** reconstruiu em Python a plataforma de ferramentas do SOC,
  numa arquitetura distribuída e cloud-native na AWS.

Alguns destaques dessa última fase: o HUD era um painel de
incidentes em tempo real projetado na sala de operações do SOC, agregando dezenas de incidentes por minuto
de todos os clientes, com o Redis como armazenamento principal, alimentado por polling e por um endpoint de
push, para nenhum analista agir sobre uma visão desatualizada. Ele trabalhou numa arquitetura
multi-datacenter para compliance no Reino Unido, com failover entre datacenters, e na migração de EC2 para
ECS. Também assumiu um pipeline ETL inacabado, entregou sozinho e o manteve por anos; ele alimentava o
Elasticsearch e o Kibana para os analistas enxergarem um mesmo ataque atingindo vários clientes ao mesmo
tempo.

Nesses 18 anos ele passou de desenvolvedor full-stack em PHP a engenheiro backend Python, trabalhando em
infraestrutura interna crítica.

## Ferramentas de conhecimento zero na Aleo (2024 a 2025)

De abril de 2024 a março de 2025 teve um contrato com a Aleo, construindo ferramentas para a Aleo Network,
um protocolo Layer 1 de criptografia de conhecimento zero. Desenvolveu em Python um pipeline que coletava
por polling e armazenava dados on-chain, uma API REST e uma interface web com dados da rede e dos blocos, e
ferramentas internas de monitoramento da rede, num time pequeno, totalmente remoto e open source.

## Um backend SaaS do zero na Titan Shark (2025 até hoje)

Desde abril de 2025 é Senior Software Engineer na Titan Shark Technology Group, num produto SaaS em estágio
inicial: um construtor de sites e CMS em que qualquer pessoa publica um site sem programar. Num time
pequeno, toma boa parte das decisões técnicas, da infraestrutura à API. Projetou do zero o backend na AWS
(Lambda, API Gateway, S3), construiu a API REST serverless do CMS e acrescentou uma integração MCP (Model
Context Protocol) para assistentes de IA criarem e editarem o conteúdo dos sites pela API. Também contribuiu
com o frontend em React, incluindo um editor WYSIWYG customizado, e construiu ferramentas internas.

## IA aplicada e estudos

O site o apresenta como engenheiro backend sênior em IA aplicada: ligar agentes de IA a backends reais,
como na integração MCP da Titan Shark. Ele também estuda a área: começou o curso de Tecnólogo em Inteligência Artificial e Machine Learning
na UNIASSELVI (maio de 2026 a 2028) e uma pós-graduação em Engenharia de Software com IA na Full Cycle
(agosto de 2026 a agosto de 2027).

Os projetos pessoais seguem a mesma linha. O prosa é uma busca semântica em PDFs técnicos, pública no GitHub, que
responde com a seção e a página exatas. Este site, zorzo.dev.br, é ele mesmo um agente de IA com RAG que
responde perguntas sobre o trabalho dele a partir de fontes revisadas, com o código público no GitHub. O
Battle of the Bits (botb.run) é um jogo de combate de robôs no navegador.
