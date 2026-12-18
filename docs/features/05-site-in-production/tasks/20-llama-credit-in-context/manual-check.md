# F05-T20 visual and text check (AC1, AC2)

On 2026-12-18 the owner read the home page's footer on a local build of zorzo-site `feature/f05-t20-llama-credit`
(served with `npm run serve`), at 1440 px in English and 390 px in Portuguese.

| Check | 1440 px, English | 390 px, Portuguese |
| --- | --- | --- |
| The credit is its own line right after the providers' paragraph | ok | ok |
| The wording, as the plan fixes it, with "Built with Llama." verbatim in English | ok | ok |
| "Llama 4 Community License" links to Meta's license page, in a new tab | ok | ok |
| "Built with Llama" shows once on the page | ok | ok |

**Verdict:** approved, after the owner's one change: the footer's providers' paragraph and the credit run to the
column's edge, like the sections, instead of the 68-character reading measure (zorzo-site `9be46db`).

Screenshots, taken with reduced motion: `footer-1440-en.png`, `footer-390-pt.png`.
