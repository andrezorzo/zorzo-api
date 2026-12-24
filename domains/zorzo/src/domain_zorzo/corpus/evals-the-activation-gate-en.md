---
doc_key: evals-the-activation-gate-en
title: "How the site is evaluated, part 4: from a new corpus to the live site, the activation gate"
kind: post
lang: en
authority: 2
source_url: https://zorzo.dev.br/blog/evals-the-activation-gate/
updated: 2026-12-23
reviewed_by_owner: true
series: How the site is evaluated
part: 4
---
# The corpus

The agent answers only from the corpus: Markdown documents André wrote or reviewed, each with front matter giving
its key, title, kind (such as résumé, career narrative, FAQ, project or post), language, authority and review flag.
Every document exists in English and Portuguese. They live in `zorzo-api/domains/zorzo/src/domain_zorzo/corpus/`,
and the corpus posts of this blog, this series included, come from that folder.

# The ingest

The ingest turns that folder into a new corpus version. It checks the whole folder before anything is embedded or
written: a document not marked as reviewed by André, with invalid front matter or an image, or holding a secret
(found by gitleaks) or personal data such as an email or a phone number, apart from his public contact details,
fails the run.

Otherwise it splits each document along its headings into chunks of about 400 tokens, embeds them and writes them
into the new version, which starts as a candidate: stored, but never served.

# Activation

> A candidate becomes the live version only with a passing pre-release run (part 5) of that same version.

For a small change, that run may be a short run (part 5): the cases the change can move, plus a fixed base set and
a retrieval sweep against the live version.

The run must also be made in production, with the models configuration that will be live and the eval set the
repository holds, and it must be the version's latest stored run, so a newer failing run overrides an older pass.
Any other run refuses the activation, names the reason and leaves the version a candidate.

A short run is checked once more at activation, against the version live at that moment, which may have changed
since the run: the change must still be small enough, the run must have asked every case the rule picks now, and
its sweep must have compared the candidate with that same live version. Otherwise the refusal names what is
missing, and a full run is needed.

The check is `activation_refusal` at `zorzo-api/packages/core/src/rag_core/ingest/pipeline.py:238`. Activation
itself is one database transaction, so exactly one version is live at any time, and a rejected candidate never
serves.

# After activation

Once a version is live, the ingest publishes the data the front needs, each chunk with its place in the 3D brain,
to R2 under a path named by its content, so the brain lights the same passages the API serves without a site
build. Each answer records the corpus version and the models version it came from, so any change can be traced to
the answers it affected.

# Changes outside the corpus

A change to the prompts, the models or the retrieval gets a full eval run by André before it merges. There is no
eval run on each pull request: it would spend the model credit on every push. A pull request's checks run the
tests against fakes, which spend nothing, and the eval gate itself runs where a version goes live, at activation,
and every night and every week on the live site (part 5).
