# 15: The post names its author, with his photo and profiles

**Status:** to do

**What to build:** A visitor sees who wrote a post and can reach him. Today the name "André de Castro Zorzo" at
the end of a post doesn't line up with the text column, and nothing links from it (owner, 2026-12-15).

- **In the post's hero:** the author's photo, his name and a short role line, under the title and subtitle, as in
  the blog post page mock of F05-T11 (`img2html/blog-post/reference.png`, outside the repos). The mock's name and
  role are AI-generated and are not reused.
- **At the end of the post:** the name aligned with the text column, and beside it links with icons to LinkedIn
  (`https://www.linkedin.com/in/andrezorzo`) and GitHub (`https://github.com/andrezorzo`), the same profiles the
  home page links to.

**Decisions owned:**
- The photo: the owner's own (2026-12-15), a 400×400 JPEG, kept outside the repos at
  `projects/site-rag/assets/author-photo.jpeg`. It is soft and grainy, so it shows small, as an avatar about the
  size GitHub's is (owner: fine at that size, even blurred). Its exact size, round crop and format on the page,
  and its alt text in each language, are the plan's.
- The icons: inline SVG in the site's stroke, with no icon library, each link with an accessible name in the
  post's language.

**Decided by the owner (2026-12-15):** the end of the post links only LinkedIn and GitHub, as icons; no résumé
link and no share links.

The role line is the owner's LinkedIn headline (2026-12-15): "Senior Backend Engineer | Python, AWS, Distributed
Systems | LLM Integrations & MCP". The Portuguese pages translate it, as the résumé and the career section are
translated, so the one-language-per-page rule holds (zorzo-site LLD, "Routes, one language per page"):
"Engenheiro Backend Sênior | Python, AWS, Sistemas Distribuídos | Integrações com LLMs e MCP". If it reads
poorly beside the photo, the owner picks another line.

**Decisions consumed from other tasks:**
- The blog post page's look (F05-T11), the home page's profile links (F05-T06).

**Blocked by:** F05-T14.

- [ ] **AC1** · Every post, in English and in Portuguese, shows the author's photo, name and role in its hero,
  and at its end the name aligned with the text column and the LinkedIn and GitHub links, each with its icon and
  an accessible name in the post's language (browser test, at 1440 px and 360 px).
- [ ] **AC2** · The photo loads from the site itself, compressed, at the size the page shows it (browser test);
  the owner's visual check is recorded in this task folder.
