---
doc_key: narrative-en
title: Career narrative
kind: narrative
lang: en
authority: 3
source_url: https://zorzo.dev.br/?lang=en#narrative
updated: 2026-12-17
reviewed_by_owner: true
---
# Career narrative

André de Castro Zorzo is a senior backend engineer based in Passo Fundo, Rio Grande do Sul, Brazil. He describes his
work as building systems that have to stay up: real-time pipelines, serverless APIs on AWS, and the plumbing that lets
AI agents use them. His career runs from his first job, in 2002, to his latest contract, which ended in November 2026,
and since 2006 he has worked remotely, mostly for companies based in the United States. About ten of those years were
spent building backend systems in Python.

## Beginnings in Porto Alegre (2002 to 2006)

His first professional role, in 2002, was at the Rio Grande do Sul state government in Porto Alegre, where
he developed the state's internal intranet portal in PHP and administered its Linux servers (SuSE, with
Samba, Apache and a proxy).

From 2003 to 2006 he worked at InStrodi, in Greater Porto Alegre, on open-source and proprietary systems.
He co-developed Cyclos, an open-source platform for local exchange and trading systems (LETS) and
community currency management, whose first version was written in PHP and the later one in Java, led the
full-cycle development of InStrodi's Punch Card system in PHP/MySQL, and maintained QCMS, the PHP CMS of
InStrodi's own website.

## Eighteen years at Alert Logic (2006 to 2024)

In April 2006 he joined Alert Logic on a friend's invitation, as a remote contract developer. Alert Logic is
one of the largest Managed Detection and Response (MDR) providers, and its 24/7 Security Operations Center
(SOC) protected more than 4,000 organizations. One reason he wanted remote work for a US company was the
chance to relocate abroad someday; that move never happened, and he kept working remotely from Brazil.

He was contracted as a developer throughout, with no other official title. He worked across several teams,
the largest with about 8 to 10 developers. He did not lead teams; he mentored some developers when they
joined the company. Over the 18 years he grew from a full-stack PHP developer into a backend Python
engineer, and the work changed with the technology:

- **Customer console, 2006 to 2015:** he built and maintained the PHP console of the Threat Manager and Log
  Manager products, where clients reviewed security events, incidents, logs and compliance reports. After
  Alert Logic acquired Critical Watch in 2015, he helped integrate it, bringing its vulnerability
  and PCI scanning into the platform and console.
- **SOC tooling, 2012 to 2016:** he built internal web applications in PHP and AngularJS that SOC
  analysts used to monitor and investigate incidents.
- **SOC backend and cloud, 2016 to 2024:** after the 2016 acquisition of Click Security, he helped define
  the migration of the SOC tooling from PHP to Python, and, with the team, rebuilt that tooling in Python
  so analysts had a single view of incidents across all products and customers.

The HUD is the work most his own from that last phase. He created it from scratch, on his own: a real-time
incident HUD projected on the SOC floor, with
Redis as the primary store so dozens of analysts could poll live data without overloading the
databases or driving up AWS costs. Later he migrated the HUD from EC2 to ECS. He also built support for a
separate UK datacenter required by compliance, so analysts kept full visibility even if the US datacenter
went down, and he took over a threat correlation ETL pipeline whose original developer had left the
company, reworked key parts, delivered it solo and maintained it for years. It fed Elasticsearch so
analysts could spot one threat hitting several customers at the same time.

## Zero-knowledge tooling at Aleo (2024 to 2025)

From April 2024 to March 2025 he had a remote contract with the Aleo Network Foundation, building tooling for the Aleo
Network, a zero-knowledge cryptography Layer 1 protocol. The team had four people and he was the only developer; the
others were DevOps and a manager. He built a Python pipeline, run as cron jobs, that polled on-chain data and stored it
in PostgreSQL; the whole blockchain explorer on top of it, with a REST API in FastAPI and PostgreSQL and a React web
interface built with AI assistance (Cursor); and internal network monitoring tools. Alongside it he kept a part-time
contract with Titan Shark Technology Group.

## A SaaS backend at Titan Shark (2024 to 2026)

From March 2024 to November 2026 he was a senior software engineer at Titan Shark Technology Group, on a remote
contract. It began after Alert Logic as a part-time contract of 20 to 30 hours a month, which he kept through his Aleo
contract, and he went full-time in April 2025, when the Aleo contract ended. The product is an early-stage SaaS web
builder and CMS that lets people publish sites without coding. In a team of three developers, working across 8
production repositories, he designed the AWS infrastructure and built the backend foundation on his own: a serverless,
multi-tenant API in Python on AWS Lambda with Cognito authentication and per-user access control. Also on his own, he
built the pipeline that builds and deploys customer sites with Astro on AWS CodeBuild, and an MCP server, shipped to
production, that lets AI agents edit and publish sites. He automated customer onboarding, so that after a Stripe payment
the platform provisions hosting, CDN, DNS and TLS on its own. He also led the team's code reviews and mentored junior
engineers. Working with Claude Code, often in several parallel sessions with git worktrees, his output grew several
times over while quality held. The contract ended on November 30, 2026, and he is available for a new one.

## AI in production, and what he studies

His AI work runs in production. At Titan Shark he built on his own, and shipped to production, an MCP server that lets
AI agents edit and publish customer sites. This site is another example: an AI agent he built that answers questions
about his work from documents he reviewed, citing a source for every claim, with an eval set that every new corpus
version must pass before it goes live, and public dashboards for its traces, evals and costs. He builds it with AI
coding agents (Claude Code) in a fixed workflow that keeps him in control: design documents first, a plan per task that
he approves, tests first, and a review loop before each merge.

He keeps studying the field: a Technologist Degree in Artificial Intelligence and Machine Learning at UNIASSELVI (May
2026 to late 2028) and a Postgraduate Specialization in Software Engineering with AI at Full Cycle Tech (August 2026 to
August 2027), both in progress. His interest in AI began years ago, with the basics of neural networks, and his goal is
to become an AI architect.

## Personal projects

His personal projects follow the same line. prosa is an early-stage semantic search over technical PDFs,
public on GitHub, that answers with the exact section and page. This site, zorzo.dev.br, is itself a
retrieval-augmented AI agent that answers questions about his work from reviewed sources, with its code
public on GitHub. Battle of the Bits (botb.run) is a robot combat game in the browser that he builds alone,
fulfilling a long-held wish to make a game. He also built, with AI-assisted development, ArtesCalc, a
quoting system used daily by a family-run macramé studio.
