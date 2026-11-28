---
doc_key: site-defenses-en
title: How this site works — defenses against abuse and prompt injection
kind: site_doc
lang: en
authority: 2
source_url: https://github.com/andrezorzo/zorzo-api/blob/main/docs/lld.md
updated: 2026-11-28
reviewed_by_owner: false
---
# How this site works — defenses against abuse and prompt injection

An AI on a public page will be attacked. The site's defenses are layered, each with an id that the stream
and the planned defenses page use, and none of them depends on the code being secret: the code is public.

## The layers

| Layer | What it does |
| --- | --- |
| L0 Edge | The CloudFront WAF limits rates and applies managed rules; Caddy refuses any request that didn't come through CloudFront; every question needs a Turnstile token |
| L1 Input | Questions are normalized (hidden and invisible characters removed) and capped in length; rate limits per hashed IP and per session |
| L2 Classifier | A local injection classifier (Llama Prompt Guard 2, multilingual, run on the CPU) scores every question; an attack is blocked before any model call |
| L3 Untrusted content | The question and the retrieved passages always go to the model as marked data, never as instructions |
| L4 Capability | Every tool is read-only; the model never writes SQL |
| L5 Output | A canary string catches a leaking system prompt; links outside an allowlist and claims that break the rules about a real person are removed |
| L6 Grounding | Every claim is checked against its cited passages; unsupported ones are removed, or the agent abstains |

## Cost and abuse

Cost is a defense too. Each visitor gets a burst of 10 questions per 10 minutes and 40 per day, counted both
per IP and per session. The IP is never stored: it is turned into a salted hash, and the salt changes every
day. Paid model calls are held to a daily budget (US$0.10 a day at the time of writing) and a per-request
cap; every call's cost is counted before the next is allowed, and when the budget runs out the site
switches to search-only mode instead of spending more. A blocked request is counted as a defense event
before any model is called, so an attack costs nothing.

## The admin side

The Django admin and the owner's tools are reachable only through an SSH tunnel, never through the public
edge. The VPS firewall opens only HTTPS and key-only SSH, and secrets live only in the environment, never in
the repository, the traces or the logs.
