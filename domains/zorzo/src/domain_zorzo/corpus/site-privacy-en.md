---
doc_key: site-privacy-en
title: How this site works — what is stored and for how long
kind: site_doc
lang: en
authority: 2
source_url: https://github.com/andrezorzo/zorzo-api/blob/main/docs/lld.md
updated: 2026-12-02
reviewed_by_owner: true
---
# How this site works — what is stored and for how long

Visitors are anonymous: there are no accounts and no logins. LGPD and GDPR apply, since André is in Brazil
and visitors can come from anywhere in the world, the US and Europe included. The design stores no visitor
personal data that its scrubbing can find.

## What is never stored

- **The IP address:** it is turned into a salted hash as soon as it enters the app, for rate limiting only,
  and the salt changes every day. The raw IP is never stored, logged or sent to a third party.
- **Personal data in questions:** questions are scrubbed of emails, phone numbers, document and card
  numbers and secrets before they are kept. A name written in a question can't be detected reliably, so
  such a question is hidden from public pages and deleted with its retention.

## Who answers the questions

The answers are written by AI models from other companies. A visitor's question, with the passages of the
site's documents it needs, is sent to Google AI Studio's free tier and to OpenRouter, which passes it to the
model's provider. Google may use what its free tier receives to improve its products, and other providers'
free tiers may do the same, so don't write personal data in a question. The IP address is never sent.

## Retention

| Data | Kept for |
| --- | --- |
| Conversation state | Until 30 minutes idle |
| Public traces of answers (redacted) | 30 days |
| Questions log (scrubbed) | 90 days |
| Defense events (blocked requests) | 90 days |
| Infrastructure logs | 14 days |
| Answer cache | 60 days |
| Retired corpus versions | 30 days |
| Full traces in LangSmith (masked) | 14 days, the provider's retention |

A nightly job deletes what has expired. The database is backed up nightly to a separate S3 bucket, with a
monthly restore test; the corpus and the brain data are not backed up, because they can be rebuilt from the
repository.

## Public traces

Every answer has a trace: each step, the model, tokens, cost and latency. LangSmith gets the full trace with
personal data masked, and Postgres keeps a redacted public copy that the planned transparency pages show.
André can remove a trace from public view.
