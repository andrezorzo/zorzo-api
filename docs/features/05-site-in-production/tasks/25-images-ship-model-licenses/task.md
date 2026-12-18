# 25: The images ship their models' licenses

**Status:** in progress

**What to build:** The public images carry third-party model files without the license copies their licenses ask
for. The `api` image bakes the rerank model `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` into `/app/models/rerank`:
its card declares Apache-2.0, its repository has no `LICENSE` file, and the repository's `NOTICE` doesn't credit it,
while Apache 2.0 section 4(a) asks to give recipients a copy of the license. Every image installs `fast-langdetect`
(a `packages/core` dependency), which ships fastText's `lid.176.ftz` under CC BY-SA 3.0; the repository's `NOTICE`
credits it, but after F05-T24 only the `api` image carries that `NOTICE`, and only in the guard's folder. Found
while planning F05-T24 (its decision 8); registered by the owner's decision (2026-12-18).

**Decisions owned:**
- Where each image carries its third-party notices (an image-wide `/app/NOTICE`, a file beside each model, or both),
  and how that sits with F05-T24's `/app/models/guard/NOTICE`.
- Where the Apache 2.0 text comes from (pinned, with its hash) and how the rerank model is credited in `NOTICE`.
- How a test proves each image holds them, in the way F05-T24 settles for the guard's notice.

**Decisions consumed from other tasks:** F05-T24's placement and test of the guard's notice.

**Blocked by:** 24 The API image ships the Llama license and notice.

- [ ] **AC1** · Each published image holds the license and notice of every third-party model it carries (the rerank
  model's Apache 2.0 text and credit in the `api` image; fastText's CC BY-SA 3.0 credit in every image that ships
  `lid.176.ftz`), checked by a test.
