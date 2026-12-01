# Residual risk: language detection in degraded mode (F01-T18)

Degraded mode has no `route`, so the question's language comes from the local detector (fast-langdetect,
bundled `lite` fastText model), with `LANGUAGE_DETECT_MIN` as the confidence floor (LLD "6.9 Answer cache").
The detector is unreliable on short questions, in both directions:

- **A correct detection under the floor** ("Tem LinkedIn?" reads `pt` at 0.34) counts as no language: a
  first question's cache lookup misses where it could have hit, and the search keeps a mirrored document by
  its best hit. That is the behaviour before F01-T18, not worse.
- **A wrong detection above the floor** ("Como funciona o cache?" reads `es` at 0.62, "e quanto custa?" reads
  `it` at 0.98) is a language the domain doesn't declare, so it matches no document and the best hit decides,
  as before. A short question misread as the *other* declared language above the floor would keep the wrong
  twin; none was seen in the samples measured on 2026-12-01 ("e o S3?" reads `en` at 0.12, under the floor).

Accepted: degraded mode is rare (budget exhausted or the models down), the worst case is the pre-F01-T18
behaviour, and a better guess needs either more text (the session's earlier turns) or a model call, which
degraded mode exists to avoid. Revisit if the eval set or the traces show degraded answers in the wrong
language.
