---
doc_key: resume-en
title: Résumé — André de Castro Zorzo
kind: resume
lang: en
authority: 3
source_url: https://zorzo.dev.br/andre-zorzo-resume.pdf
updated: 2026-11-28
reviewed_by_owner: false
---
# Résumé — André de Castro Zorzo

Senior Backend Engineer | Python, AWS & AI Integration. Based in Passo Fundo, Rio Grande do Sul, Brazil.

## Summary

André is a senior backend engineer with more than 20 years of experience, mostly working remotely for
US-based companies, and about ten years building backend systems in Python. He spent 18 years at Alert
Logic, one of the largest Managed Detection and Response (MDR) providers, building the systems behind a 24/7
Security Operations Center (SOC) that protected 4,000+ organizations. Most recently he built the backend
foundation of a multi-tenant SaaS platform on AWS serverless, including an MCP server in production that
lets AI assistants edit customer websites. Working with Claude Code at scale, his output grew several times
over while quality held. He is pursuing a degree in AI and Machine Learning and a postgraduate
specialization in Software Engineering with AI.

## Skills

- **Languages and frameworks:** Python, FastAPI, Tornado, TypeScript, JavaScript, React, Astro, PHP.
- **AWS:** Lambda (container images, layers, Lambda@Edge), API Gateway, DynamoDB, S3, CloudFront, Route 53,
  Certificate Manager, Cognito, SES, SQS, SNS, EventBridge, Kinesis, EC2, ECS, ElastiCache, CloudWatch, IAM,
  Secrets Manager.
- **Infrastructure and CI/CD:** CloudFormation, SAM, AWS CDK, CodeBuild, ECR, Docker, GitHub Actions.
- **Data:** PostgreSQL, MySQL, DynamoDB, Redis, Elasticsearch, Kibana, ETL pipelines.
- **Testing:** pytest, Vitest, React Testing Library, Playwright.
- **AI:** Model Context Protocol (MCP), LLM integrations, Claude Code, Cursor, parallel agentic development.
- **Integrations and security:** Stripe billing and webhooks, PostHog, Cognito with social login, OAuth2,
  multi-tenant access control, SSRF protection.
- **Spoken languages:** Portuguese (native), English (C1).

## Experience: Titan Shark Technology Group Inc

Senior Software Engineer, remote contract, March 2024 to November 2026 (a few hours a week until March 2025,
full-time since April 2025).

Backend engineer on an early-stage SaaS web builder and CMS platform that lets users create and publish
websites without coding, in a team of three developers. He worked across 8 production repositories, in a
pipeline releasing to production several times per sprint.

- **Platform foundation:** built the backend foundation of the platform, a serverless, multi-tenant API in
  Python on AWS Lambda, with Cognito authentication and per-user access control.
- **Self-service onboarding:** automated a manual, per-customer setup process. After a Stripe payment, the
  platform provisions hosting, CDN, DNS and TLS on its own, leaving customers only to point their domain to
  it.
- **AI agent access (MCP):** shipped an MCP server to production that lets AI agents edit and publish sites,
  with tiered access separating editing from production deploys.
- **Agent file uploads:** fixed failed and corrupted uploads from AI agents by replacing base64 transfer
  with scoped, short-lived S3 pre-signed URLs.
- **AI-assisted productivity:** used Claude Code extensively; after the team adopted it, his output grew
  several times over while quality held, with no increase in reverted changes.
- **Parallel agentic development:** runs multiple Claude Code sessions in parallel with git worktrees,
  splitting work between implementation and review.
- **Code review and mentoring:** led the team's code reviews and mentored junior engineers.

Key technologies: Python, AWS serverless, CloudFormation, SAM, CDK, CodeBuild, Docker, GitHub Actions,
DynamoDB, Cognito, Stripe, PostHog, MCP, Claude Code, pytest, Playwright, React, Astro.

## Experience: Aleo Network Foundation

Software Developer, remote contract, April 2024 to March 2025.

Built tooling for the Aleo Network, a zero-knowledge cryptography Layer 1 protocol, in a small, fully
remote team in an open-source environment: a team of four in which André was the only developer (the
others were DevOps and a manager).

- **Data ingestion:** developed a polling-based pipeline in Python to collect on-chain data at regular
  intervals and store it in PostgreSQL.
- **Blockchain explorer:** built the explorer's REST API with FastAPI and PostgreSQL, plus a React web
  interface built with AI assistance (Cursor), exposing network and block data to internal and external
  users.
- **Monitoring:** developed internal network monitoring tools used by the core team.

Key technologies: Python, FastAPI, PostgreSQL, REST APIs, React, Cursor.

## Experience: Alert Logic

Software Developer, remote contract, April 2006 to April 2024 (18 years).

18 years at one of the largest Managed Detection and Response (MDR) providers, growing from full-stack PHP
developer to backend Python engineer, building customer-facing products and the 24/7 SOC's critical
internal systems. He was contracted as a developer, with no other official title. He worked across several
teams, the largest with about 8 to 10 developers; he did not lead teams, and he mentored some developers
when they joined Alert Logic.

### Customer console (PHP, 2006 to 2015)

- **Customer console:** built and maintained the customer-facing console for the Threat Manager and Log
  Manager products, where clients reviewed security events, incidents, logs and compliance reports.
- **Critical Watch integration:** part of the team integrating Critical Watch after its 2015 acquisition,
  bringing its vulnerability scanning data into the platform and expanding the console so clients could
  configure and review PCI and vulnerability scans.

### SOC tooling (PHP, AngularJS, about 2012 to 2016)

- **Analyst tools:** built and maintained internal web applications supporting SOC analysts in monitoring
  and investigating incidents across the customer base.

### SOC backend and cloud (Python, AWS, 2016 to 2024)

- **Click Security integration:** after the 2016 acquisition of Click Security, helped define the migration
  of the SOC tooling from PHP to Python, integrated with the platform Click Security was building.
- **SOC tooling in Python:** rebuilt the SOC tooling in Python, giving analysts a single view of incidents
  across all products and customers.
- **Real-time incident HUD:** created the HUD from scratch, on his own, as its sole developer: the
  real-time incident display projected on the SOC operations floor, aggregating tens of incidents per
  minute. He used Redis as the primary data store so dozens of analysts could poll live data at once
  without overloading the databases or driving up AWS costs, and later migrated the HUD from EC2 to ECS.
- **Multi-datacenter and compliance:** built support for a separate UK datacenter required by compliance,
  so analysts kept full visibility even if the US datacenter went down.
- **Threat correlation ETL:** took over an in-progress ETL pipeline when its original developer left the
  company, reworked key parts, delivered it solo and maintained it for years, feeding Elasticsearch so
  analysts could spot threats hitting multiple customers at the same time.

Key technologies: Python, Tornado, Redis, AWS (EC2, ECS, Lambda, Kinesis, SQS, S3, DynamoDB),
Elasticsearch, Kibana, PHP, AngularJS, Perl, MySQL.

## Experience: InStrodi

Software Developer, April 2003 to March 2006, Greater Porto Alegre, Brazil.

- **Open source and products:** co-developed Cyclos, an open-source Java platform for community currency
  systems, led development of a punch card system in PHP and MySQL, and maintained a CMS used across client
  sites.

## Experience: Governo do Estado do RS

Software Developer, March 2002 to December 2002, Porto Alegre, Brazil. His first professional role.

- **Intranet and infrastructure:** developed the Rio Grande do Sul state government's intranet portal in
  PHP and administered its Linux servers.

## Personal project: quoting system for a macramé studio

Built, with AI-assisted development, a system for registering items, products and quotes, used daily to
calculate customer quotes for his wife's macramé studio. He reviewed its security and applied PostgreSQL
row-level security (RLS) to protect each user's data. It is installable on phones and desktops as a PWA.

Key technologies: React 19, TypeScript, Vite, Tailwind CSS, Supabase (Auth, PostgreSQL, RLS), PWA.

## Education

- **UNIASSELVI, Brazil:** Technologist Degree in Artificial Intelligence and Machine Learning, May 2026 to
  late 2028, in progress.
- **Full Cycle, Brazil:** Postgraduate Specialization in Software Engineering with AI, August 2026 to
  August 2027, in progress.

## Contact

LinkedIn (linkedin.com/in/andrezorzo), GitHub (github.com/andrezorzo), email (andre_zorzo@yahoo.com) and
Instagram (@zorzo.dev.br).
