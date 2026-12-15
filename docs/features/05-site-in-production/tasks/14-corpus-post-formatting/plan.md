# Plan for F05-T14: The corpus posts read in shorter blocks

Task: [task.md](task.md) · Spec: [spec.md](../../spec.md) · PRD: [prd.md](../../prd.md)

## Criteria

The 19 corpus posts are the files of kind `post` in `domains/zorzo/src/domain_zorzo/corpus/`, 38 files in all.
The scenarios follow the owner's decisions of 2026-12-15 (section "Decisions taken by the owner").

### AC1

**Mark:** unit test, in zorzo-api's CI; plus the site's build on the branch, recorded

**Scenario:**

1. **The rules hold in every post.** Given the 38 post files, when CI runs `tests/ingest/test_corpus_posts.py`,
   then no post has a paragraph (top level, in a list item or in a callout) over `POST_PARAGRAPH_MAX_WORDS`, more
   than `POST_CALLOUTS_MAX` callouts, or a construct outside LLD "Corpus posts on the blog", "Formatting"; and the
   two files of each pair have the same blocks in the same order. A failure names the file, the line and the rule.
2. **The check fires.** Given one Markdown snippet per refused case (a paragraph of 81 words, one in a list item,
   one in a callout, two callouts, a thematic break, a setext heading, a hard line break, indented code, a fence
   with a language, strikethrough, a footnote marker, a task list item, an image, raw HTML, a nested block quote,
   a callout holding a list), the check returns one finding for each; a snippet with every allowed construct (an
   80-word paragraph, both kinds of list, one callout, a fenced block with no language, a table, inline code)
   returns none.
3. **The site builds them.** `manual-check.md` records zorzo-site `main` built with `ZORZO_API_DIR` at the
   branch's commit: exit 0, every corpus post page written in both languages. This is the site's own refusal list
   (raw HTML, links outside `link_hosts`, the series rules, the figures' sections) on the new text.

**Planned test:** unit, `tests/ingest/test_corpus_posts.py`:
`test_every_corpus_post_keeps_the_formatting_rules` (parametrized per post), `test_each_post_pair_has_the_same_blocks`
(per pair) and `test_the_formatting_check_finds_each_broken_rule` (parametrized per snippet, plus the clean one).

### AC2

**Mark:** integration test (existing, unchanged), and document

**Scenario:**

1. **The existing corpus tests pass unchanged** on the branch:
   - `test_every_corpus_post_opens_whole_within_get_document_cap`: every post still fits `CONTEXT_MAX_TOKENS`
     (decision "Size: what the reformat costs");
   - the reference tests: every code reference is still in the table and in both languages, and each zorzo-api
     line holds its anchor; run once more with `ZORZO_SITE_DIR` at a zorzo-site checkout of `origin/main`, so the
     zorzo-site lines are checked too (all seven hold today);
   - `tests/evals/test_zorzo_eval_set.py::test_the_zorzo_eval_set_cites_only_the_real_corpus`: the real corpus
     still ingests and every expected source exists (no `doc_key` changes).
2. **The retrieval runs (decided 5).** `eval-run.md` records two local candidates, ingested with the real
   embedder (Ollama `bge-m3`) and never activated: the base commit's corpus and the branch's. Each gets
   `--dataset golden --layer retrieval` and `--dataset facts --layer retrieval`, with the eval judge on local
   Ollama and no API key in the environment, as F04-T13's `eval-run.md` did. Cost: none. The table gives recall at
   `RERANK_TOP_N` and MRR per language for both candidates. It passes when every case that found its expected
   sources on the base candidate still finds them on the branch's; an MRR drop over 0.05 in a language is examined
   case by case in the record, for the owner's call.
3. **The gate in production** is not this task's run: once the branch merges, the corpus job of F05-T05 ingests
   it and runs the full pre-release run before activation, as for any corpus change (LLD "6.1 Corpus version");
   before delivery is live, the first production ingest does. `eval-run.md` names which one applies at merge.

**Planned test:** the existing tests above; no new test.

### AC3

**Mark:** owner's check, recorded

**Scenario:** Given the site built locally from the branch (AC1 step 3) and served with `npm run serve`, when the
owner reads each reformatted post, then `post-review.md` records, per post and language, his verdict (approved as
written, or the changes he asked for, each applied and read again), and, per post, every word the reformat added
or removed (from `git diff --word-diff`), so he sees that no claim changed. `manual-check.md` holds one part per
series at 1440 px in English and 390 px in Portuguese (ten screenshots) and the build's commit.

## Contract

The contract doesn't change: no route, stream event or table is created, changed or removed. The corpus files are
data, and their front matter doesn't change (decision "What stays").

## Contract verification

Nothing to verify: the contract doesn't change.

## Decisions

### What the task changes

- **Only the posts' bodies.** Each paragraph over the limit is split where its idea turns; three or more parallel
  items become a list; at most one passage per post becomes a callout; the text is otherwise kept word for word.
  The only words added are a list's lead-in where the sentence needs one ("Three things happen:"), and, in
  `how-the-site-works`, the trims of decision "Size". The rules are LLD "Corpus posts on the blog", "Formatting"
  (written in this plan commit).
- **What stays,** in both languages:
  - every `#` heading, word for word, and no heading is added or removed. The page's anchors
    (`/blog/<base>/#<anchor>`) and contents stay, the three existing figures files keep their `section`
    (zorzo-site `src/content/figures/`), and F05-T12 places its figures in sections whose names it already
    surveyed. Each chunk's heading path stays too;
  - the front matter, `updated` included: the date tells a reader when the content last changed, and a reformat
    changes no content; a new date on all 19 would also reorder the blog index, which sorts by it;
  - `reviewed_by_owner: true`. The owner's AC3 verdict on each file comes before the merge, which is his call
    (medium tier). Setting `false` while drafting, as new posts do, would fail the real-corpus ingest test and the
    site build the owner reads the posts on. Precedent: an edit that moves a code reference keeps the flag;
  - every code reference, as inline code, in both languages, and every table row: the tables of
    `how-the-site-works` and `reading-the-dashboard` are F05-T13's (below).
- **Both languages together.** Each split, list and callout is made in both files of a pair, so the blocks match
  (the new pair test). Portuguese runs about 8% longer, so it is the language that binds the limit.
- **Line wrapping:** a corpus file's lines stay wrapped at no more than 120 characters, as today.

### The formatting rules and where they live

- **Where:** zorzo-api `docs/lld.md`, section 5, "Published data", "Corpus posts on the blog", a new bullet
  "Formatting", next to the code-reference and size rules every post already follows; the two values in section 9.
  It is a rule that spans tasks (`AGENTS.md`, "Rules that span tasks"), and every new post task reads that bullet
  list. Not in the corpus folder: the ingest reads every `.md` there as a document.
- **The rules** (the LLD bullet is the text):
  - a paragraph: one idea, at most `POST_PARAGRAPH_MAX_WORDS` words (decided 1), counted as the whitespace-separated
    words of its Markdown source, inline code and links included; in a list item and a callout too;
  - a list for three or more parallel items, ordered when their order matters, one level deep;
  - a callout: a block quote of paragraphs only, for the one thing not to miss, text the post already states; at
    most `POST_CALLOUTS_MAX` (decided 3);
  - a code block: fenced, no language, only code the post presents; references stay inline (decided 4);
  - nothing else the blog would flatten or refuse (zorzo-site `src/markdown/allowlist.mjs`: a thematic break, a
    strikethrough, a footnote, a task list item, a hard break and an image lose their form) plus a setext heading
    and indented code, which are easy accidents; a table's form is F05-T13's;
  - the two files of a pair have the same blocks in the same order.
- **What the test can't judge:** whether a sentence should have been a list, and whether a callout is the one
  thing to keep. Those are the owner's reading (AC3).

### The check

- **Where (decided 2):** in zorzo-api's `tests/ingest/test_corpus_posts.py`, beside the size and
  reference tests every post already passes, so the PR that changes a post fails in CI before it merges.
  zorzo-api's CI doesn't build the site, and the site's build runs only after a merge (the deploy hook), so a
  refusal there would come after the bad text is on `main`.
- **How:** `formatting_findings(body: str, first_line: int) -> list[str]` parses the body with markdown-it-py
  (`MarkdownIt("commonmark").enable(["table", "strikethrough"])`) and walks the tokens:
  - a `paragraph_open` at any depth, whose `inline` token's `content` has more than `POST_PARAGRAPH_MAX_WORDS`
    words by `str.split()`;
  - a block token outside the allowed set: `heading_open` with ATX markup (`#`…), `paragraph_*`,
    `bullet_list_*`, `ordered_list_*`, `list_item_*`, `blockquote_*`, `fence` with an empty `info`, and the
    table tokens. So `hr`, `html_block`, `code_block` (indented), a setext heading (markup `=` or `-`) and a fence
    with a language are findings;
  - a block quote inside a block quote, or holding anything but paragraphs; more than `POST_CALLOUTS_MAX`
    top-level block quotes;
  - an inline child `image`, `html_inline`, `hardbreak` or `s_open`; a text holding `[^` (a footnote marker,
    which markdown-it core doesn't parse); a list item whose text starts with `[ ]`, `[x]` or `[X]` (a task list
    item, likewise).

  Each finding is `"<file>:<line>: <rule>"`, the line counted in the file (the token's `map` plus the front
  matter's lines).
- **The pair test** compares, per base, the sequence of top-level blocks (kind, a heading's text excluded, a list's
  item count) of the `en` and `pt` files.
- **The values** are module constants named as in LLD section 9 (`POST_PARAGRAPH_MAX_WORDS = 80`,
  `POST_CALLOUTS_MAX = 1`), after the imports. They aren't runtime limits, so they stay out of `limits.yaml` and
  out of `model_config_version`.
- **Library (decided): markdown-it-py,** already in `uv.lock` at 4.3.0 (released 2026-11-10, over two weeks old)
  as `rich`'s dependency, added to the `dev` group as `markdown-it-py>=4.3.0`. Checked in the installed 4.3.0: its
  token stream gives `paragraph_open` at every depth with the `inline` source, `fence.info`, `hr`, `hardbreak`,
  `s_open` with strikethrough enabled, and `image` and `html_inline` children. It follows CommonMark like the site's
  remark, so a paragraph is the same block on both sides. Rejected: a hand-written line parser (lazy continuation
  lines, fences and nested quotes are where it would differ from the page); mistune (not installed, its own
  dialect); running the site's remark pipeline from pytest (Node and a zorzo-site checkout in zorzo-api's CI).
  Gap, accepted: footnotes and task lists are GFM extensions markdown-it core doesn't parse, so they are caught as
  text patterns; any other GFM-only construct passes the check, and the site's own refusals still apply.
- **Round posts** (zorzo-site `src/content/rounds/*/post-*.md`) are out of scope: they are zorzo-site's text,
  written per round, and the task names the corpus posts.

### Size: what the reformat costs

- **The chunker hides paragraph breaks.** `MarkdownHeaderTextSplitter` (langchain-text-splitters 1.2.0, read in
  the installed source) joins a section's blocks with two spaces and a line break, and its lines with a line break,
  so `RecursiveCharacterTextSplitter` sees no blank line. Every section of every post but one is under 1,600
  characters (`CHUNK_TOKENS` at 4 characters per token), so a section stays one chunk: splitting a paragraph adds no
  chunk and moves no boundary. The exception is `dashboard-defenses`' "Blocks per layer" (2,713 characters in
  English, 2,988 in Portuguese), two chunks whose split point moves with the new line breaks.
- **What grows:** splitting a paragraph adds 2 characters to its chunk (a line break becomes two spaces and a line
  break), a list item 2 (`- `), a callout line 2 (`> `), a code fence 8, a lead-in its words. `get_document` counts
  3 characters per token (`CHARS_PER_TOKEN`), rounded up per chunk.
- **Room left under `CONTEXT_MAX_TOKENS`** (2,500), measured on the base commit with the test's own chunker:
  `how-the-site-works` 172 tokens in English and **0 in Portuguese**; `understanding-the-code-request` 329 / 223;
  `understanding-the-code-backend` 383 / 276; every other post over 450 in both. So only `how-the-site-works-pt`
  can't grow at all (decided 7).
- **Retrieval:** a reformatted section is a new chunk hash, so nearly all 243 post chunks are embedded again
  (locally by Ollama, in production at the corpus job; no provider call) and get new ids, and the brain's points
  move a little at the next publish. The text is the same words, so similarity should barely move; AC2's runs
  measure it. Full-text search ignores the list and quote markers. A chunk that opens with a list or callout shows
  its marker in the brain's chunk card (zorzo-site LLD "Brain data", "Chunk card"), as five sections' chunks do
  today; accepted.
- **A new corpus version** with the same eval set and models config: the answer cache starts empty for it, as for
  any corpus change (LLD "6.9 Answer cache").

### Coordination with F05-T13 and F05-T12

- **F05-T13 (planned in parallel; owner's split, 2026-12-14):** the form of a table in a post is F05-T13's
  decision, and this task changes no table: the table rows of `how-the-site-works` ("Data | Kept for") and
  `reading-the-dashboard` ("Page | What it reads") stay byte for byte, and the paragraph limit doesn't count table
  cells. Its plan recommends keeping both tables and adds an LLD bullet after "How a post's Markdown shows on its
  page"; the "Formatting" bullet here sits two bullets earlier, so the two LLD edits don't touch, and it points to
  F05-T13's table rule instead of repeating it. If F05-T13 changes those tables after all, whichever task merges
  second rebases, and in `how-the-site-works-pt` the size room of decision "Size" is checked again.
- **F05-T12 (blocked by this task):** it adds figures into the reformatted text. Every `#` heading stays (decision
  "What stays"), so its survey's section names hold. A figure closes its section, after the section's last block,
  whatever that block now is.

### The implementer's decisions

- Where exactly each paragraph splits, and the wording of a list's lead-in, within the rules; the owner reads
  each (AC3).
- Which passage, if any, becomes a post's callout; a post with none is fine.
- The snippet texts of the check's unit test, one case per refused construct of AC1 step 2.

### Decisions taken by the owner

The owner took every recommendation below on 2026-12-15; the alternatives stay as the record.

- **Decided 1 (task, "Decisions owned"): the paragraph limit.** Taken: a. Counted on the base commit, with list
  item paragraphs:
  - a. 80 words. 72 English and 77 Portuguese paragraphs (of 206 each) split; about six lines at the post's 44rem
    measure. Portuguese median is 70 words, so most paragraphs already fit.
  - b. 60 words. About 107 and 112 split; shorter blocks, but many two-sentence paragraphs would break mid-thought,
    and more splits mean more growth in the posts near the size cap.
  - c. 100 words. Only 50 and 58 split; 90-word blocks stay, which is close to what the owner called walls.
- **Decided 2 (task, "Decisions owned", "where post authoring is ruled"; AC1's mark): where the check lives.**
  Taken: a. AC1 says "build test"; under a it is read as zorzo-api's CI test plus the site's build recorded
  on the branch, and AC1's text stays.
  - a. zorzo-api's `tests/ingest/test_corpus_posts.py` (as above). Fails the PR before merge; markdown-it-py as a
    dev dependency.
  - b. zorzo-site's content sync refuses the post, naming the file, like its other post refusals. The page's own
    parser, but it fails only at the site build after the corpus merged (zorzo-api's CI doesn't build the site),
    and it is a zorzo-site change.
  - c. Both. The same rule coded twice, in two languages.
- **Decided 3 (task, "Decisions owned"): callouts per post.** Taken: a.
  - a. At most one per post, optional (`POST_CALLOUTS_MAX` 1). The callout keeps its weight; most posts have one
    rule or cost worth it.
  - b. At most one per section. More emphasis, but a page with five callouts flattens it again.
  - c. Exactly one per post. Forces a callout where nothing qualifies.
- **Decided 4 (task, "What to build": "a code block where the post shows code"): code blocks.** Taken: a.
  - a. None added now. No post shows code today (the inline code is names and references, which stay inline), so
    a block would be new text. The rule is written for later posts.
  - b. Add a short block in a few named posts (candidates: the activation gate's three commands in
    `evals-the-activation-gate`, an acceptance criterion's line in `how-this-was-built-tasks-and-plans`). Each is
    a new claim the owner approves, no test holds it to the code, and the test already refuses a repo path inside
    a block.
- **Decided 5 (AC2): the eval run, and what it costs.** Taken: a.
  - a. The free retrieval runs of AC2 step 2, before and after (no provider call; the judge on local Ollama, as
    F04-T10 and F04-T13 did). The gated metrics (faithfulness, citation validity …) need the real models and run
    at the production gate after merge (AC2 step 3), paid from the owner's pipeline: about US$0.10, up to about
    US$0.30, capped at `EVAL_RUN_BUDGET_USD` (F05-T05 plan, "What each eval run costs"). AC2's text says so,
    in the wording the owner approved with this decision (task.md, changed in this plan commit).
  - b. As a, plus a golden run with the real models on the branch's candidate, as F04-T10's run 2: about US$0.04,
    with the owner's authorization. Shows the answers stay grounded on the new chunks, before merge.
  - c. A full pre-release run locally: about US$0.10 to US$0.30, and the run links only to the local candidate,
    so production still runs its own.
- **Decided 6 (task, "Decisions owned"): the order, and whether the work splits by series.** Taken: a.
  - a. One PR, drafted and read series by series: "How this was built" first, as the pilot (the longest
    paragraphs, 176 to 213 words, no list, one reference), read by the owner before the rest so the rules are
    calibrated on it; then "Understanding the code" (150 to 181 words, most references, least size room), "Reading
    the dashboard" (`dashboard-defenses` at 172), "How the site is evaluated", and `how-the-site-works` last (the
    size work of decided 7, after F05-T13 settles its table). One corpus version, one pair of retrieval runs, one
    production gate run.
  - b. One PR per series (five). Smaller reads, but five corpus versions, five production gate runs once delivery
    is live (about US$0.50 to US$1.50), and F05-T12 waits for the last anyway.
  - c. One PR, all 19 at once with no pilot. Fastest to draft; a rule the owner dislikes is found after 38 files.
- **Decided 7 (size): `how-the-site-works-pt` is at the `get_document` cap (0 tokens to spare).** Taken: a.
  - a. Reformat it within the cap: the Portuguese file pays its markers back by trimming words that carry no claim
    (a repeated subject, a filler phrase), each trim listed in `post-review.md` for the owner. The existing cap
    test proves it fits. The next growth of this post makes it a series anyway (LLD rule).
  - b. Split it into a two-part series now. Changes its `doc_key`s, page addresses, the home page's link to it,
    golden cases' expected sources (a new eval set version) and F05-T12's first figure post.
  - c. Leave it out of this task. Its paragraphs of 121 and 138 words stay, and AC1 fails for it unless its text
    changes.

## Files and interfaces

- `domains/zorzo/src/domain_zorzo/corpus/<base>-{en,pt}.md`, the 19 pairs of kind `post`: bodies only.
- `tests/ingest/test_corpus_posts.py`: the constants `POST_PARAGRAPH_MAX_WORDS` and `POST_CALLOUTS_MAX`;
  `formatting_findings(body: str, first_line: int) -> list[str]`; the three tests of AC1; the module docstring
  names F05-T14.
- `pyproject.toml` (`dev` group: `markdown-it-py>=4.3.0`) and `uv.lock`.
- Task folder, in the PR: `post-review.md`, `eval-run.md`, `manual-check.md` with its ten screenshots, and
  `review-nits.md` when a review leaves nits.
- No zorzo-site change.

## Existing tests that change

None changes behavior. `test_corpus_posts.py` gains three tests; its size and reference tests and
`test_the_zorzo_eval_set_cites_only_the_real_corpus` stay as they are and must pass on the new text (AC2).

## Data change

A new corpus version: locally, the two candidates of AC2 (never activated); in production, the corpus job after
merge (F05-T05). No eval set, models config or schema change.

## Documents updated

- `docs/lld.md`, section 5 "Published data", "Corpus posts on the blog": a new bullet "Formatting" (planned,
  F05-T14), after the code-reference and size bullet: the paragraph, list, callout, code block and refused
  constructs rules, the pair rule, and the test that enforces them.
- `docs/lld.md`, section 9 "Values and configuration", "Rule values": `POST_PARAGRAPH_MAX_WORDS` (80 words) and
  `POST_CALLOUTS_MAX` (1), source the test, after `CHUNK_TOKENS` / `CHUNK_OVERLAP`. They are decided 1 and 3.
- `docs/lld.md` header date: 2026-12-15.
- `task.md`: Status "in progress"; AC2's text as the owner approved it with decided 5 (2026-12-15).
