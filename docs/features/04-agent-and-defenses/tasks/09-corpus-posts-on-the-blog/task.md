# 09: Corpus posts on the blog

**Status:** to do

**What to build:** A visitor reads "How the site works" on the site's blog, in English or Portuguese, and the agent answers questions about the site from the same text, citing it. The post is one Markdown file per language in zorzo-api's corpus (a `<doc_key>-<lang>` pair, like the other corpus documents), drafted by Claude and reviewed by André, and its blog page is generated from that file by zorzo-site's blog tool, never copied by hand. A page may show images kept in zorzo-site; the corpus text stays text. Posts may form a short series read in order. This task delivers the mechanism with its first post; F04-T10 to F04-T13 add the others (spec "Corpus posts on the blog").

**Decisions owned:**
- How a corpus document is marked as a post and as part of a series (its order and series name), and its kind (zorzo's `domain.yaml` already declares a `post` kind, unused so far).
- How zorzo-site's blog tool reads a post from the zorzo-api corpus (it already reads zorzo-api's domain folder for `link_hosts`), and how the post pages sit with the eval round posts of F02-T14 on the blog index.
- How a post page places its images (stored in zorzo-site, referenced by the page only).
- Which existing `site_doc` documents "How the site works" absorbs or replaces (spec "Notes", existing site documents; the owner's call).

**Decisions consumed from other tasks:**
- The blog of F02-T14: its tool `tools/build_posts.py`, page layout, language switch, front matter refusals and `--check` (zorzo-site `docs/lld.md`, "7. Blog"). F05-T01 moves them to Astro (content collections, Markdown plugins, a build that fails instead of `--check`, one URL per language): AC2's wording is to be revisited when this task is planned.
- The tool source and `get_document` / `search_corpus` behavior (01, 02).

**Blocked by:** F02-T14 Model eval per stage: its blog in zorzo-site (branch `feature/f02-t14-blog`), merged first; F05-T01 Site built by Astro, so the posts are built by Astro from the start (owner's decision, 2026-12-08).

- [ ] **AC1** · A corpus document pair marked as a post is ingested, searched by `search_corpus` and opened by `get_document` like any other document; documents not marked as posts ingest, search and render on the site exactly as before.
- [ ] **AC2** · zorzo-site's blog tool writes one static page per post from the zorzo-api corpus file, in both languages, with no copy of the post's text kept in zorzo-site; `--check` fails, naming the page, when the corpus file changed and the page wasn't rebuilt.
- [ ] **AC3** · The blog tool refuses a post whose file lacks `reviewed_by_owner: true`, as the ingest does, so an unreviewed post reaches neither the agent nor the blog.
- [ ] **AC4** · A post page can show an image stored in zorzo-site; the corpus file holds no image reference the agent could cite, and no passage or citation of the post carries an image.
- [ ] **AC5** · Posts of one series show their series name and link to the previous and next post in order, in both languages.
- [ ] **AC6** · "How the site works" (EN and PT) is drafted by Claude from the HLD, the LLD and the code, reviewed by André (`reviewed_by_owner: true`, the review recorded in this task folder), and is on the blog index.
- [ ] **AC7** · A golden eval case per language asks how the site works and expects "How the site works" among its sources; the eval run passes it.
- [ ] **AC8** · The `site_doc` documents the post absorbs, per the owner's answer, are removed from the corpus or kept, and eval cases that cite a removed document are updated.
- [ ] **AC9** · zorzo-api LLD "6.1" and "3. Configuration", "Domain values", record how a document is marked as a post; zorzo-site LLD "7. Blog" records corpus posts, series and images.
