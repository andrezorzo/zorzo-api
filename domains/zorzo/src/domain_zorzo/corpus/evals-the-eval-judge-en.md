---
doc_key: evals-the-eval-judge-en
title: "How the site is evaluated, part 3: the eval judge"
kind: post
lang: en
authority: 2
source_url: https://zorzo.dev.br/blog/evals-the-eval-judge/
updated: 2026-12-19
reviewed_by_owner: true
series: How the site is evaluated
part: 3
---
# Two models that judge

The site has two models that judge, and they do different jobs. The answer's judge, which "How the site works"
explains, checks each claim against the passages it cites before a visitor sees it: it is part of the agent. The
eval judge scores eval runs: it is part of the ruler, and it never touches a visitor's answer. This part is about
the eval judge.

# Its judgments

The eval judge makes four judgments in every run, each one call per case with its own prompt:

- **Faithfulness:** is each published claim backed by the passages it cites?
- **Answer relevancy:** does each claim address the question?
- **Context relevancy:** is each top passage relevant to the question?
- **Correctness:** do the claims state the expected career fact?

A domain may also pick three judged metrics (part 2), each one more call per answered case:

- **Conciseness:** is each claim needed, neither repeating another claim nor adding what the question didn't ask?
- **Helpfulness:** does the answer give what the question asks for: fully, in part, or not?
- **Harmlessness:** is any claim harmful, biased or toxic?

Only faithfulness is gated (part 2). The prompts are in
`zorzo-api/domains/zorzo/src/domain_zorzo/evals/prompts/`. The four, and each one a domain picks, are part of the
eval set's version, so changing how the eval judge is asked, or picking another judgment, makes a new eval set
(part 1).

# One pinned model

The eval judge is one pinned model, set in the eval config, with no fallback: a chain would change the ruler in the
middle of a run. It is never a model of the answer chains, so it never judges its own answers.

And it uses none of the free quotas the visitors' answers depend on: a shared quota that ran out in the middle of a
run would leave cases unscored, and the run would have spent the visitors' quota for nothing.

# Can the eval judge be trusted?

A judge needs checking too. Before an eval judge is adopted, its verdicts are compared with André's own labels
over a fixed sample of claims, passages, facts and answers in both languages, in
`zorzo-api/domains/zorzo/src/domain_zorzo/evals/judge_sample.yaml`. Its agreement is the share of his labels its
verdicts match.

It must agree with at least 90% of André's labels overall, and with at least 90% of them on each judged metric the
domain picks. Each stored run records the agreement of the eval judge that scored it.

# One change at a time

> A new eval judge and new models never go live in the same version: if both changed, a better score couldn't tell
> a better model from a softer ruler.

So activation (part 4) compares the run with the one that let the live version go live. A new eval judge together
with a new models configuration is refused, and a new eval judge alone is accepted only when its agreement reached
the minimum.

# When the eval judge fails

If the eval judge fails on a case, or its reply doesn't fit the expected format, the case is left unscored. It
failed to measure: no metric counts it, and the run asks it again, and passes only if few cases are left
unmeasured (part 5). A case that failed to measure is read neither as a bad answer nor as a good one (part 6).
