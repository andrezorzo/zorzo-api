# F05-T16: the owner's decisions during implementation

- **Default social card shows the brain** (2026-12-16): the plan ("Every indexed page's head", `og:image` on every
  page) made the default card from the blog's default art (`cover-default.svg`'s ribbons) and excluded the brain's
  poster, because it is a render of the CC BY-SA mesh and a card made from it would carry that license. The owner
  found the ribbon card weak and chose the brain: `src/assets/og-default.png` keeps the same text ("André de Castro
  Zorzo" and "zorzo.dev.br", JetBrains Mono 600, dark left side) and shows the brain's poster
  (`public/assets/poster.webp`) on the right, fading into the background, with the brain's credit in a bottom corner
  in a discreet blue ("3D brain: Nevit Dilmen, NIH 3D · CC BY-SA 4.0", the home page's wording). Consequence: the
  card is a derivative of the mesh and is CC BY-SA 4.0, recorded in zorzo-site's `src/assets/LICENSE` and its
  `docs/lld.md` section 8, "Assets and licenses"; `head.ogImageAlt` in both languages now describes the brain.
- **The card's look, after the owner's check** (2026-12-16): the name on one line (38 px), the credit smaller (9 px)
  and a darker blue (`#4A5B85`), the home page's dark blue backdrop gradient behind the brain, and a sharper brain: a
  lossless capture committed as zorzo-site `tools/og-card/brain.png` (made by `tools/og-card/capture_brain.py`, also
  CC BY-SA 4.0), because the poster's lossy WebP looked blurred at the card's size.
