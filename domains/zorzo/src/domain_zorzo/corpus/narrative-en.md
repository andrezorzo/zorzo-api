---
doc_key: narrative-en
title: Career narrative
kind: narrative
lang: en
authority: 3
source_url: https://zorzo.dev.br/dash/sources#narrative-en
updated: 2026-11-28
reviewed_by_owner: false
---
# Career narrative

André de Castro Zorzo is a senior backend engineer based in Passo Fundo, Rio Grande do Sul, Brazil. He
describes his work as building systems that have to stay up: real-time pipelines, serverless APIs on AWS,
and the plumbing that lets AI agents use them. His career spans more than 20 years, from his first job in
2002 to today, and since 2006 he has worked remotely with teams based in the United States.

## Beginnings in Porto Alegre (2002 to 2006)

His first professional role, in 2002, was at the Rio Grande do Sul state government in Porto Alegre. There
he developed the state's internal intranet portal in PHP and also administered the Linux servers it ran
on (SuSE, with Samba, Apache and a proxy), besides IT support for Windows and Office.

From 2003 to 2006 he worked at InStrodi, in Greater Porto Alegre, on open-source and proprietary systems in
Java and PHP. He co-developed Cyclos, an open-source Java platform for local exchange and trading systems
and community currencies, led the full-cycle development of InStrodi's Punch Card system in PHP/MySQL, and
maintained QCMS, a CMS used across several client sites.

## Eighteen years at Alert Logic (2006 to 2024)

In April 2006 he joined Alert Logic, a Managed Detection and Response (MDR) provider whose 24/7 Security
Operations Center (SOC) protects more than 4,000 organizations. It was also the start of his remote work
with US-based teams. He stayed for 18 years, and the job changed with the technology:

- **Full-stack, about 2006 to 2012:** he built and maintained the customer console in PHP for the Threat
  Manager and Log Manager products, where clients reviewed security events, incidents, logs and compliance
  reports, and brought the scan data of Critical Watch, a company Alert Logic acquired, into the platform.
- **SOC tooling, about 2012 to 2016:** he moved to the internal web applications the SOC analysts used to
  monitor and investigate incidents across the customer base, in PHP and AngularJS.
- **Backend and cloud, about 2016 to 2024:** he rebuilt the SOC tooling platform in Python on a distributed,
  cloud-native architecture on AWS.

Highlights of that last phase follow. The HUD was a real-time
incident display projected on the SOC operations floor, aggregating tens of incidents per minute across
all customers, with Redis as the primary store fed by a polling loop and a push endpoint so analysts never
acted on a stale view. He worked on a multi-datacenter architecture for UK compliance, with failover across
datacenters, and on the move from EC2 to ECS. He also took over an unfinished ETL pipeline, delivered it on
his own and maintained it for years; it fed Elasticsearch and Kibana so analysts could see one attack
hitting many customers at once.

Over those 18 years he grew from a full-stack PHP developer into a backend Python engineer working on
critical internal infrastructure.

## Zero-knowledge tooling at Aleo (2024 to 2025)

From April 2024 to March 2025 he had a contract role at Aleo, building tooling for the Aleo Network, a
zero-knowledge cryptography Layer 1 protocol. He developed a Python ingestion pipeline that polled and
stored on-chain data, a REST API and web interface for network and block data, and internal network
monitoring tools, in a small, fully remote, open-source team.

## A SaaS backend from scratch at Titan Shark (2025 to today)

Since April 2025 he has been a senior software engineer at Titan Shark Technology Group, on an early-stage
SaaS product: a web builder and CMS that lets people publish sites without coding. In a small team he makes
many of the technical decisions, from infrastructure to the API. He designed the AWS backend from scratch
(Lambda, API Gateway, S3), built the serverless CMS REST API, and added an MCP (Model Context Protocol)
integration so AI assistants can create and edit site content through the API. He also contributed to the
React frontend, including a customized WYSIWYG editor, and built internal tooling.

## Applied AI and studies

His site presents him as a senior backend engineer working on applied AI: connecting AI agents to real
backends, as with the MCP integration at Titan Shark. He is also studying the field: he started a technologist degree in Artificial Intelligence and
Machine Learning at UNIASSELVI (May 2026 to 2028) and a postgraduate specialization in Software Engineering
with AI at Full Cycle (August 2026 to August 2027).

His personal projects follow the same line. prosa is a semantic search over technical PDFs, public on GitHub,
that answers with the exact section and page. This site, zorzo.dev.br, is itself a retrieval-augmented AI
agent that answers questions about his work from reviewed sources, with its code public on GitHub. Battle
of the Bits (botb.run) is a robot combat game in the browser.
