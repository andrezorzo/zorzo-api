# Manual check: F05-T14

AC1 step 3 (the site builds the reformatted posts) and the screenshots of AC3, 2026-12-15.

## The build

- zorzo-site: `main` at `3a4cc02` (the same as `origin/main`, with F05-T13's results tables), in its main
  checkout. The first build, at `cf73571`, came before F05-T13's merge; the owner read the posts on this one.
- zorzo-api: this branch, `feature/f05-t14-corpus-formatting`, at `cc1e6b76`, given as `ZORZO_API_DIR`. The
  pages record it: `<meta name="zorzo-api-commit" content="cc1e6b76c250e12a3825689af4c10eb131456876">`.
- Command, from the zorzo-site checkout: `ZORZO_API_DIR=<the f05-t14-api worktree> npm run build` (Astro 7.4.13,
  Node 24.15.0).
- Result: exit 0, 54 pages built. Every corpus post page is written in both languages: the 19 posts at
  `dist/blog/<base>/index.html` and `dist/pt/blog/<base>/index.html`, 38 pages. So the site's own refusals (raw
  HTML, links outside `link_hosts`, the series rules, the figures' sections) pass on the new text.
- The build's warnings were there before this task: the vite chunk size warning, and "Entry figures →
  `<base>/figures.yaml` was not found" for posts with no figures file yet.

## The screenshots

The built site was served by `python3 tools/serve.py 4173` from the same checkout, and each page was opened in
Chromium (Playwright) and captured whole. One part per series, English at 1440 px and Portuguese at 390 px. No
page was wider than its viewport at either width.

| Series | Part | English, 1440 px | Portuguese, 390 px |
| --- | --- | --- | --- |
| How this was built | 1, from idea to spec | [en](how-this-was-built-idea-to-spec-en-1440.png) | [pt](how-this-was-built-idea-to-spec-pt-390.png) |
| Understanding the code | 1, the request | [en](understanding-the-code-request-en-1440.png) | [pt](understanding-the-code-request-pt-390.png) |
| Reading the dashboard | 5, the defenses page | [en](dashboard-defenses-en-1440.png) | [pt](dashboard-defenses-pt-390.png) |
| How the site is evaluated | 1, the eval set | [en](evals-the-eval-set-en-1440.png) | [pt](evals-the-eval-set-pt-390.png) |
| How the site works | (one post) | [en](how-the-site-works-en-1440.png) | [pt](how-the-site-works-pt-390.png) |

Seen in them: paragraphs in short blocks, ordered and bulleted lists drawn as lists, the callout drawn as the
blog's boxed block quote, and the table of `how-the-site-works` as it was; `reading-the-dashboard`'s became a list
(`post-review.md`). The
owner's reading of each post is in `post-review.md`.
