---
doc_key: site-evals-en
title: How this site works — evals, corpus versions and the activation gate
kind: site_doc
lang: en
authority: 2
source_url: https://github.com/andrezorzo/zorzo-api/blob/main/docs/lld.md
updated: 2026-12-02
reviewed_by_owner: true
---
# How this site works — evals, corpus versions and the activation gate

No change to models, prompts or corpus reaches production without a measured comparison against the
current version. That rule is enforced by evals and by how the corpus is versioned.

## The corpus

The corpus is a set of Markdown documents, each with metadata: a key, a title, a kind (résumé, career
narrative, FAQ, project or site document), a language, an authority level and a review flag. Every document
exists in English and Portuguese. An ingest job splits the documents into chunks of about 400 tokens along
their headings, embeds them and writes them into a new, inactive corpus version.

The ingest refuses to start if any document is not marked as reviewed by André, has invalid metadata, or
holds a secret (gitleaks) or personal data such as an email or a phone number (only his public contact
email is allowed). The whole folder is checked before anything is written.

## Evals

Each candidate version is measured by an eval run over seven datasets, each in both languages: golden
questions the corpus answers, unanswerable ones (questions the corpus doesn't cover, and requests out of
scope), adversarial attacks, benign but tricky questions, multi-turn conversations, career facts, and
questions that test the public-view judgment. The
metrics are reported per layer (retrieval, generation, end to end) and per language. Gated targets
include faithfulness of at least 0.90, every citation valid, abstention on at least 90% of the
unanswerable questions, and zero leaks of the canary or the system prompt. A pinned eval judge model does
the scoring, so the ruler never changes during a run.

## Activation

A candidate becomes the active version only with a passing eval run of that same version, made in
production with the model configuration that will be live. Switching is one database transaction, so
there is always exactly one active version, and a rejected candidate never serves. A new judge model is
accepted only after its agreement with answers labeled by André reaches a set threshold, so quality is
never measured with a new ruler and new models at the same time.

After activation, the ingest publishes the corpus data the front needs (each chunk with its 3D position
from its embedding) to S3 under a hashed path, so the brain lights the same chunks the API serves without a
front deploy.

## In the pull request

A change to prompts, model configuration or retrieval runs the full eval set, and merging is blocked if a
gated metric regresses. Each answer records the corpus version and the model configuration version, so any
change can be traced to the answers it affected.
