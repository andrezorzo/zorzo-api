# Excerpt redaction: residual risk

Accepted risk from the F02-T12 security review (below its 0.8 bar, recorded as the rules ask).

- **The excerpt is cut before it is redacted.** `excerpt()` (`services/stream.py`) cuts each hit's text to
  `EXCERPT_CHARS` when the stream event is built, and the trace recorder redacts the stored trace afterwards.
  A personal-data token or secret split by the cut (an e-mail cut to `john@exa...`) may no longer match its
  detector, so its first part would be stored unredacted. Impact is low: the excerpts come from the active
  corpus, which is the site's own public content reviewed by the owner. Redacting before cutting would change
  the plan's cut rule and contract (owner call).
- **The live stream carries the excerpt unredacted**, like every other corpus-derived field of the stream; only
  the stored trace is redacted (LLD "Stored trace").
