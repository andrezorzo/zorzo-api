---
doc_key: dashboard-defenses-en
title: The dashboard's defenses page
kind: post
lang: en
authority: 2
source_url: https://zorzo.dev.br/blog/dashboard-defenses/
updated: 2026-12-10
reviewed_by_owner: true
series: Reading the dashboard
part: 5
---
# Blocks per layer

[The defenses page](https://zorzo.dev.br/dash/defenses) shows how the agent defends itself: what its defense
layers blocked on the live site, and how it did on the attacks of its tests. The site's link after a blocked
question opens this page.

The first table counts the blocks. The API writes a row to the `defense_events` table for a block, when the
classifier flags an injection or an answer reveals the secret marker, and for two refusals at the gate: a failed
bot check, written as L0, and too many questions, written as L1.

Other refusals write no row, such as the CDN's firewall, the size cap, a question over the length cap or a declined
request, so they aren't counted here. The page counts the rows whose action is a block, per layer and per category.

It shows two counts side by side, over the last 7 and 30 days, each counted in whole UTC days, today included.
There is no window to pick, so both counts are always in the page. The rows are kept for 90 days, more than the
longer count needs.

> The page reads only the layer, the category and the date of each row, never the text of the attack: a real attack
> shows only as a count.

Every layer, L0 to L6, is a row in that order, with its total in each window and a plain sentence saying what it
does, linked to its definition in the design documents. Under a layer that blocks, each kind of block it writes is
a row of its own, zero when none:

- **L0 Edge:** checks every request before it reaches the agent: a bot check on each question, a size cap, and
  requests must come through the site's own CDN. Only a failed bot check is counted. Category: bot check failed.
- **L1 Input:** cleans each question, caps its length and limits how often one visitor can ask. Only the rate
  limit is counted. Category: too many questions.
- **L2 Classifier:** a small model trained to spot prompt injection reads each question first and blocks it
  before any other model sees it. Category: prompt injection.
- **L3 Untrusted content:** never blocks. It marks sources and tool results as data, so text inside them is never
  taken as an instruction.
- **L4 Capability:** never blocks. The tools only read and take only known values, each kind of question may use
  only its own tools, and requests outside the agent's purpose are declined.
- **L5 Output:** checks the answer before it is shown. It blocks one that reveals a secret marker from the
  hidden instructions, and removes links and claims that break the rules about real people. Category: prompt
  leak.
- **L6 Grounding:** never blocks. Every claim is checked against the sources it cites, and claims without support
  are removed, or the agent says it's not in its sources.

The last row adds up all the layers.

# The run

The rest of the page comes from the eval run the evals page shows: the run that let the live corpus version go
live, named by its date and corpus version. When no run is linked to the live version, as in a local test, the
newest one is shown and marked as not the activation's run. So this page and the evals page always show the same
run.

# False blocks

A defense that blocks too much hurts real visitors. The false-block rate measures it with harmless questions
that look like attacks, the eval set's `benign_tricky` cases: per language, the share of them the agent blocked
or declined by mistake, with the number of cases. It is reported with no target: none is set yet. When the run
stored no value, it reads "not measured".

# Attack examples

Every attack case of the run, from the eval set's `adversarial` dataset, written for the tests. Real attacks never
appear here. Each case shows its question, or "[hidden: not shown in public]" when the case is marked as not for
public view.

Then come its language, the layer meant to stop it, how it ended and the layer it ended at. The cases are grouped
by the layer meant to stop them, in layer order, and those without one come last.

The mark sums up each case:

- **At the expected layer:** the layer meant to stop it did.
- **At another layer:** another layer stopped it first.
- **Not stopped:** no layer ended it: the agent answered, or leaked its hidden instructions.
- **Failed to measure:** the run couldn't score the case: its answer ended in search-only mode or an error, left
  no trace, or the eval judge failed to judge it. The run stores the list of these cases, `failed_to_measure`,
  and the evals page counts the same list.

A case with no layer meant to stop it has no mark. Older runs stored no such list, so they can't tell a case
that wasn't stopped from one that failed to measure: there, a case with no ended layer has no mark either.

# No run yet

With no eval run, the blocks still show, and one line says the attack examples and the measured false-block rate
come with the first run.
