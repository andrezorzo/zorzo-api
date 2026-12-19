# F05-T27 residual risk

The pin tests read `infra/Dockerfile` with a small static reader (`joined_instructions` and
`dockerfile_image_references` in `tests/infra/test_dockerfile.py`), not with BuildKit's parser. Four review rounds
closed the plausible bypasses (unnamed stages, flag order, case, comments inside continuations, heredoc bodies,
mount keys). These gaps remain, accepted because each needs unusual Dockerfile syntax and the Dockerfile is high
risk tier, so a human reads every change to it:

- **`<<NAME` inside a quoted string of a RUN.** BuildKit keeps quotes inside one word, so `"run.sh <<EOF"` is no
  heredoc; the reader opens one and skips the lines up to a later line that is exactly `EOF`. An unpinned `FROM`
  between them would pass. A quote-aware word splitter would close it.
- **A `# escape=` parser directive**, which changes the continuation character from `\`.
- **Several heredocs opened on one line** (`RUN <<A <<B`): only the first is tracked.
- **Instructions in JSON form** that carry `--from=` or `--mount=` tokens in unusual positions.

What would end it: reading the Dockerfile with BuildKit's own parser (for example `docker buildx build --call
outline`, or a maintained parser library) if the Dockerfile grows past one base image and one mount.
