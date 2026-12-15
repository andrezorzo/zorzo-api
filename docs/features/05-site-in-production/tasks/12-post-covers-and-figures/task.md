# 12: A cover for every post, and more figures in the posts

**Status:** in progress

**What to build:** Every blog post opens with a cover image, and the posts carry more figures in their body.
The owner's example is `cover-reference.jpg` (2026-12-14): the continuity he wants is the scene, not its text.
The image is a dark room with the site's palette, a screen showing the post's subject (here the live
dashboard), mint and lilac ribbons crossing it, and the kind pill, title and subtitle on the left. Every
cover follows that scene, so the blog reads as one series, and continues the look of the blog post page
(F05-T11).

- **Covers:** one per post, for the round post and the 19 corpus posts of kind `post`, in both languages.
  The image holds only the art. The kind pill, title and subtitle are HTML over it, in the post's language,
  so one image serves both languages and the text stays readable, selectable and translated. The example's
  text is AI-generated and is not reused.
- **Figures:** the posts that have no figure today (16 of the 19 corpus posts, and the round post) get
  figures that show what the text explains, through the corpus posts' existing figures
  (`src/content/figures/<base>/figures.yaml`, F02-T38) and the round post's folder. Each figure has alt text
  and a caption in both languages.

**Decisions owned:**
- How a post names its cover (a field beside the figures, or a fixed file name) and what the blog shows when a
  post has none yet, so a new post never fails the build for lack of one.
- Which figures each post gets, and of what kind: a capture of the real page (dashboard, site, as F02-T38
  did), a diagram drawn as SVG, or generated art. A capture or diagram shows real data or the real flow;
  generated art never stands for a screen or a number.
  A flow (the request's path, the build workflow, the activation gate) is drawn as an SVG diagram in a
  hand-drawn style like Excalidraw's: boxes and arrows with a rough stroke, in the site's palette, with real text
  labels in each language, never as generated art, whose text image models garble (owner, 2026-12-14).
  `how-the-site-works` is the first candidate.
  The path of a question (`how-the-site-works`, "The path of a question") is an animated SVG of that diagram, not
  a GIF: a dot travels the arrows and each box lights in its turn (question, gate, agent, search, model, cited
  answer); with `prefers-reduced-motion` it stays still (owner, 2026-12-14).
  The plan surveys every post, section by section, and lists where a figure helps the reading, its kind
  (diagram, chart of real data, capture, animation) and why; the owner approves that list before any figure is
  drawn. Body figures are SVG wherever SVG can carry them, drawn to the polish of `cover-reference.jpg`'s
  ribbons, glow and dark gradients (owner, 2026-12-14).
- The prompt of each cover and of each generated figure. The owner generates the images in his own image tool
  from prompts the task writes (owner, 2026-12-14); no image API is called. A prompt describes the scene, the
  site's colors (by hex), the light, the screen's subject and the framing, keeps the left third empty for the
  HTML text, and asks for no text, no logo and no brand in the image. A shared base keeps the scene the same
  across posts, and each post adds only its subject.
  Beside the generated covers, the plan makes one cover as an SVG prototype (the ribbons, the glow and a
  stylized screen of the post's subject) for the owner to compare with the generated one and choose the
  covers' medium (owner, 2026-12-14). The prompts are a record in this task folder
  (`image-prompts.md`), with the owner's verdict on each image he brings back.
- Whether the cover is also the post's social preview image (`og:image`), and at what size.

**Decisions consumed from other tasks:**
- The blog post page's look (F05-T11), the blog's pages and post kinds (`docs/lld.md`, "Blog"), the figures
  of corpus posts (F02-T38).

**Blocked by:** F05-T11, F05-T14 (the figures go into the reformatted text).

- [ ] **AC1** · Every post, in English and in Portuguese, opens with its cover, the art as an image with alt
  text and the pill, title and subtitle as text in the post's language (browser test; owner's visual check of
  the covers side by side, recorded in this task folder).
- [ ] **AC2** · Every post that had no figure has at least one, each with alt text and a caption in both
  languages, and the build still fails a figure that breaks the blog's rules (build test).
- [ ] **AC3** · The covers and figures load from the site itself, in a compressed format at the size the page
  shows them, and below the fold they load lazily (browser test). The weight limit per image is the plan's
  decision.
