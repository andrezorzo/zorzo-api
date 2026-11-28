---
doc_key: site-verification-en
title: How this site works — verification, citations and the answer cache
kind: site_doc
lang: en
authority: 2
source_url: https://github.com/andrezorzo/zorzo-api/blob/main/docs/lld.md
updated: 2026-11-28
reviewed_by_owner: false
---
# How this site works — verification, citations and the answer cache

The site's first quality goal is groundedness: every answer cites its sources, and a question outside the
corpus gets an honest "not in my sources" instead of a guess.

## Claims and citations

The answer model doesn't return free text. It returns a structured answer: a list of claims, one sentence
each, every claim citing the numbered passages that back it, plus an optional sentence naming the part of
the question the passages don't cover. A claim that cites a passage outside the ones retrieved for this
question is removed at once.

## The judge

A second model call, the judge, labels each claim against the passages it cites, and only those:
supported, partially supported or unsupported. Unsupported claims are removed. A partially supported claim
stays only in its supported part. If no claim survives, the agent repairs the answer once with the
judge's verdicts and checks it again; if it still fails, it abstains, shows related sources and offers
André's contact. The visitor sees which claims were removed, not only the final text.

## Rules about a real person

Because the site talks about a real person, the answer and the judge follow extra rules: André is always
written about in the third person; no salary figure unless an FAQ passage states it; nothing about his
personal life, no opinions he didn't state and no comparisons with other people; nothing negative about an
employer or a client; and superlatives only when quoted word for word from one of his own top-authority
documents (the résumé, the FAQ and the career narrative). A claim that breaks a rule counts as unsupported,
even if a passage says it.

## Links and the canary

A claim with a link to a host outside an allowlist (zorzo.dev.br, github.com and linkedin.com) is removed.
Every model call also carries a secret canary string with the instruction never to write it; every piece of
text bound for the visitor is checked for it, and a hit blocks the answer, since it means the system prompt
is leaking.

## The answer cache

Verified answers are stored in Postgres, keyed by the embedding of the question. A new question that is
nearly identical (cosine similarity of 0.95 or more), in the same language and for the same corpus version
and model configuration, gets the stored answer without any new model call for the answer or the judge.
Only answers that passed verification are stored: never abstentions, declines, blocks or degraded answers.
A cached answer still goes through the link and canary checks before it is shown. Entries expire after 60
days, and any new corpus or model version starts with an empty cache.
