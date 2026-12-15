---
doc_key: how-this-was-built-idea-to-spec-en
title: "How this was built: from idea to spec"
kind: post
lang: en
authority: 2
source_url: https://zorzo.dev.br/blog/how-this-was-built-idea-to-spec/
updated: 2026-12-10
reviewed_by_owner: true
series: How this was built
part: 1
---
# The path in one view

André builds the site alone. He decides what to build, and AI coding agents (Claude Code) write most of the code,
along one path:

1. a product brief, then the architecture (HLD, LLD and ADRs);
2. per feature, a PRD, a spec and its tasks;
3. per task, a plan he approves in its own plan commit, code written test first, a review loop, a pull request, and
   a merge decided by risk tier.

Everything is Markdown in the zorzo-api repository, which is also the issue tracker. Each step is run by a skill: a
set of instructions an agent loads. Most come from two public MIT sources, the [Full Cycle course
repository](https://github.com/devfullcycle/imersao-ia1) and [Matt Pocock's
skills](https://github.com/mattpocock/skills), with a few local changes.

The rules live in `zorzo-api/AGENTS.md`, and when a skill disagrees with it, `AGENTS.md` wins. This series states
them as they were on the date above, and that file is the current source. This part goes from the idea to the spec;
part 2 covers tasks and plans, and part 3 the code, the review and the merge.

# The project documents

Before any feature, the project has its documents in `docs/`:

- The product brief says what is built and for whom: the scope of the first version, what stays out, and how
  success is measured.
- The HLD says how the system is organized and why: the parts, how they talk, and the decisions.
- The LLD says how each part works inside, at a level that lets someone code without guessing: rules, values,
  states, tables and routes.
- An ADR records one decision with the alternatives discarded, in one numbering for the HLD and the LLD.
- The roadmap lists the features, their dependencies and their status, and the glossary holds the domain's words,
  used in every document.

> One rule keeps them consistent: a fact has one owner, and every other document points to it by document and
> section title, never by a copy that could drift.

# The brief: product-brief

`product-brief` turns an idea into a written brief by interview, at the start of a product whose scope isn't
written yet. It walks a template one section per round: it names the section, asks one to four numbered questions,
suggests an answer only when what the user already said gives grounds for one, and waits before the next section,
since an answer can change the ones after it.

What the user doesn't know is written "to be defined" and listed as an open question: no number, price or
competitor is invented. Success metrics are kept to a few, each with a target and a deadline. The skill always
saves a draft, and only the owner says the brief is ready.

# The architecture: hld and lld

`hld` and `lld` write the two design documents, each in three modes:

- Create builds the document by interview, section by section.
- Review checks the whole document, and starts only when asked.
- Update is a point change in the middle of another task, such as a swapped integration or a new value, with no
  interview.

The boundary between them is one question: does this change when the code is refactored without changing the
design? If so, it belongs to the LLD. The LLD marks each module, table, route and task as existing, planned or to
detail, so no prose like "today the code has" ages without warning.

A decision becomes an ADR only when it is hard to reverse, would surprise a reader without context, and came from a
real choice. `AGENTS.md` makes the update mode part of the path: a task that changes what the HLD or the LLD
records loads the skill before editing the file.

# A feature: prd

A feature is something a visitor can do, described with no technical detail, and its number is assigned once and
never changes. `prd` writes its product requirements when a feature is planned. Before a line is written, it asks
at least two clarifying questions: why now, what proves it worked, and which constraints the documents don't hold
yet. The PRD then follows a fixed schema:

- a summary with the problem, the solution and the success criteria;
- personas, user stories and acceptance criteria;
- what is not a goal;
- for an AI feature, what the agent may do and never does, and how its output is evaluated;
- and the product risks, each with a mitigation.

Success points to the brief's metrics by name, never to a new indicator nobody measures. The PRD holds no file
paths or code, which age fast, and no architecture, which is the spec's.

# Stress-testing: grilling and domain-modeling

`grill-with-docs`, which starts only when André types it, loads two skills. `grilling` interviews him relentlessly
over a design tree, where every decision branches into the ones that hang from it.

It asks in rounds: each round holds every question whose prerequisites are settled, numbered, each with a
recommended answer, worded so that "yes" accepts it. Looking up facts is the agent's job; the decisions are
André's. It ends when no branch is left silently assumed.

`domain-modeling` works alongside it:

- it challenges a term that conflicts with the glossary,
- proposes a precise word for a fuzzy one,
- tests relations with edge-case scenarios,
- checks claims against the code,
- and writes glossary terms the moment they settle, not in a batch at the end,
- and offers an ADR only when a decision passes the three tests.

# The spec: to-spec

`to-spec` also starts only when typed, and it doesn't interview: it sums up the conversation and the code into the
feature's spec. It first sketches the test seams, the points where the feature will be tested: existing ones before
new ones, as high as possible, and as few as possible, ideally one. André confirms them before the spec is written.
The spec has fixed sections:

- the problem and the solution from the user's side,
- a long list of user stories,
- the implementation decisions (modules, interfaces, schema, contracts),
- the testing decisions (what makes a good test, which modules, earlier examples),
- what is out of scope,
- and notes.

Like the PRD, it holds no file paths or code. The spec follows the HLD, the LLD and the ADRs, pointing to them, and
part 2 starts from it.
