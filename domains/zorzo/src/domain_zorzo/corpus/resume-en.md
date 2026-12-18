---
doc_key: resume-en
title: Résumé — André de Castro Zorzo
kind: resume
lang: en
authority: 3
source_url: https://zorzo.dev.br/andre-zorzo-resume.pdf
updated: 2026-12-17
reviewed_by_owner: true
---
# Résumé — André de Castro Zorzo

Senior Backend Engineer | Python, AWS & AI Integration. Based in Passo Fundo, Rio Grande do Sul, Brazil.
Email andre_zorzo@yahoo.com, LinkedIn linkedin.com/in/andrezorzo, GitHub github.com/andrezorzo.

## Summary

André is a senior backend engineer with more than 20 years of experience, mostly working remotely for
US-based companies, and about ten years building backend systems in Python. He spent 18 years at Alert
Logic, one of the largest Managed Detection and Response (MDR) providers, building the systems behind a 24/7
Security Operations Center (SOC) that protected 4,000+ organizations. Most recently he built the backend
foundation of a multi-tenant SaaS platform on AWS serverless, including an MCP server in production that
lets AI agents edit and publish customer websites. He is pursuing a degree in AI and Machine Learning and a postgraduate
specialization in Software Engineering with AI.

## Skills

- **Languages and frameworks:** Python, FastAPI, Tornado, TypeScript, JavaScript, React, Astro, PHP.
- **AWS:** Lambda, API Gateway, DynamoDB, S3, CloudFront, Route 53,
  Certificate Manager, Cognito, SQS, SNS, EventBridge, Kinesis, EC2, ECS, ElastiCache, CloudWatch, IAM,
  Secrets Manager.
- **Infrastructure and CI/CD:** CloudFormation, SAM, AWS CDK, CodeBuild, ECR, Docker, GitHub Actions.
- **Data:** PostgreSQL, MySQL, DynamoDB, Redis, Elasticsearch, Kibana, ETL pipelines.
- **Testing:** pytest, Vitest, React Testing Library, Playwright.
- **AI:** Model Context Protocol (MCP), LLM integrations, Claude Code, Cursor, parallel agentic development.
- **Integrations and security:** Stripe billing and webhooks, PostHog, Cognito with social login, OAuth2,
  multi-tenant access control.
- **Spoken languages:** Portuguese (native), English (fluent, C1).

## Experience: Titan Shark Technology Group Inc

Senior Software Engineer, remote contract, March 2024 to November 2026 (part-time, 20 to 30 hours a month, until March
2025; full-time from April 2025).

Backend engineer on an early-stage SaaS web builder and CMS platform that lets users create and publish
websites without coding, in a team of three developers. He worked across 8 production repositories, in a
pipeline releasing to production several times per sprint.

- **Platform foundation:** designed the AWS infrastructure and built the backend foundation of the platform
  on his own, a serverless, multi-tenant API in Python on AWS Lambda, with Cognito authentication and
  per-user access control.
- **CMS front-end foundation:** built on his own the React foundation of the CMS, with AI-assisted coding
  tools: Cognito sign-in, API integration and the WYSIWYG editor, before a web designer joined and took
  over the UI and UX.
- **Site build and deploy pipeline:** built on his own the pipeline that builds and deploys customer sites
  when they publish, with Astro in a Docker image on AWS CodeBuild, S3 and CloudFront.
- **Self-service onboarding:** automated a manual, per-customer setup process. After a Stripe payment, the
  platform provisions hosting, CDN, DNS and TLS on its own, leaving customers only to point their domain to
  the platform.
- **AI agent access (MCP):** built on his own and shipped to production an MCP server that lets AI agents
  edit and publish sites.
- **Agent file uploads:** fixed failed and corrupted file uploads from AI agents by redesigning the upload
  flow on S3.
- **AI-assisted productivity:** used Claude Code extensively; after the team adopted it, his output grew
  several times over while quality held, with no increase in reverted changes.
- **Parallel agentic development:** ran multiple Claude Code sessions in parallel with git worktrees,
  splitting work between implementation and review.
- **Code review and mentoring:** led the team's code reviews and mentored junior engineers.

Key technologies: Python, AWS (Lambda, API Gateway, DynamoDB, S3, CloudFront, Route 53, Cognito, CodeBuild),
CloudFormation, SAM, CDK, Docker, GitHub Actions, Stripe, PostHog, MCP, Claude Code, pytest, Playwright,
React, Astro.

## Experience: Aleo Network Foundation

Software Developer, remote contract, April 2024 to March 2025.

Built tooling for the Aleo Network, a zero-knowledge cryptography Layer 1 protocol, in a small, fully
remote team in an open-source environment: a team of four in which André was the only developer (the
others were DevOps and a manager).

- **Data ingestion:** developed a polling-based pipeline in Python, run as scheduled cron jobs, to collect
  on-chain data at regular intervals and store it in PostgreSQL.
- **Blockchain explorer:** built the whole explorer on his own: the REST API with FastAPI and PostgreSQL,
  plus a React web interface built with AI assistance (Cursor), exposing network and block data to internal
  and external users.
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
- **Critical Watch integration:** helped integrate Critical Watch after its 2015 acquisition, bringing its
  vulnerability and PCI scanning into the platform and console.

### SOC tooling (PHP, AngularJS, 2012 to 2016)

- **Analyst tools:** built internal web applications supporting SOC analysts in monitoring and
  investigating incidents.

### SOC backend and cloud (Python, AWS, 2016 to 2024)

- **Click Security integration:** after the 2016 acquisition of Click Security, helped define the migration
  of the SOC tooling from PHP to Python.
- **SOC tooling in Python:** helped the team rebuild the SOC tooling in Python, giving analysts a single
  view of incidents across all products and customers.
- **Real-time incident HUD:** created the HUD from scratch, on his own, as its sole developer: the
  real-time incident HUD projected on the SOC floor. He used Redis as the primary data store so dozens of
  analysts could poll live data without overloading the databases or driving up AWS costs.
- **Multi-datacenter and compliance:** built support for a separate UK datacenter required by compliance,
  keeping full visibility even if the US datacenter went down. He migrated the HUD from EC2 to ECS.
- **Threat correlation ETL:** took over an in-progress ETL pipeline when its original developer left the
  company, reworked key parts, delivered it solo and maintained it for years, feeding Elasticsearch so
  analysts could spot threats hitting multiple customers at once.

Key technologies: Python, Tornado, Redis, AWS (EC2, ECS, Lambda, Kinesis, SQS, S3, DynamoDB),
Elasticsearch, Kibana, PHP, AngularJS, MySQL.

## Experience: InStrodi

Software Developer, April 2003 to March 2006, Greater Porto Alegre, Brazil.

- **Open source:** co-developed Cyclos, an open-source platform for Local Exchange & Trading Systems
  (LETS) and community currency management, on both its first version in PHP and the later one in Java.
- **Product development:** led full-cycle development of InStrodi's Punch Card system in PHP/MySQL, and
  maintained QCMS, the PHP CMS of InStrodi's own website.

## Experience: Governo do Estado do RS

Software Developer, March 2002 to December 2002, Porto Alegre, Brazil. His first professional role.

- **Intranet and infrastructure:** developed the Rio Grande do Sul state government's internal intranet
  portal in PHP and administered its Linux servers (SuSE): Samba, Apache, proxy.

## Personal project: ArtesCalc, a quoting system for a macramé studio

Built, with AI-assisted development, ArtesCalc, a system for registering items, products and quotes, used
daily to calculate customer quotes for a family-run macramé studio. He reviewed its security and applied PostgreSQL
row-level security (RLS) to protect each user's data. It is installable on phones and desktops as a PWA.

Key technologies: React 19, TypeScript, Vite, Tailwind CSS, Supabase (Auth, PostgreSQL, RLS).

## Education

- **UNIASSELVI, Brazil:** Technologist Degree in Artificial Intelligence and Machine Learning, May 2026 to
  2028, in progress.
- **Full Cycle Tech, Brazil:** Postgraduate Specialization in Software Engineering with AI, August 2026 to
  August 2027, in progress.

## Contact

LinkedIn (linkedin.com/in/andrezorzo), GitHub (github.com/andrezorzo), email (andre_zorzo@yahoo.com) and
Instagram (@zorzo.dev.br).
