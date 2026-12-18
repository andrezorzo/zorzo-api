# 24: The API image ships the Llama license and notice

**Status:** in progress

**What to build:** The API image (`infra/Dockerfile`, `api` target) bakes the Llama Prompt Guard 2 files into
`/app/models/guard`, and the images are public GHCR packages, so anyone who pulls one gets a copy of the Llama
Materials. The Llama 4 Community License asks that a distributed copy come with a copy of the agreement (1.b.i(A))
and the attribution notice "within a “Notice” text file distributed as a part of such copies" (1.b.iii). The
repository's `NOTICE` holds both, but the image copies only `pyproject.toml`, `uv.lock`, `packages`, `apps`,
`domains` and `config`, and the model download fetches only the pinned model files. The image gains the notice
beside the models. Found while planning F05-T20 (its decision 9); registered by the owner's decision (2026-12-18).

**Decisions owned:**
- Where the notice sits in the image (beside the models in `/app/models/guard`, at `/app`, or both), and whether
  the export's own `LICENSE` file is fetched as a pinned file too, from the license's text quoted in F05-T20's plan.
- How a test proves a built image holds it, without a heavy image build in every CI run if one isn't there today.

**Decisions consumed from other tasks:** F05-T20's reading of the license (its plan's quotes of 1.b.i and
1.b.iii).

**Blocked by:** none.

- [ ] **AC1** · A built API image holds the Llama 4 Community License notice ("Llama 4 is licensed under the Llama 4
  Community License, Copyright © Meta Platforms, Inc. All Rights Reserved.") and the license's text in a "Notice"
  file distributed with the model files, checked by a test.
