# 16: The site and its posts are found by search engines and AI answers

**Status:** in progress

**What to build:** Someone who searches for André, or for a subject a post covers, finds the site and its posts
near the top, in a search engine or in an AI answer that cites its sources (owner, 2026-12-15). Today each page
has its `description`, `og:title`, `og:description`, `og:url` and `hreflang` alternates (zorzo-site LLD,
"Routes, one language per page"), and nothing else for search.

- **Technical:** the sitemap (`sitemap-index.xml`) with every page in both languages and its alternates, a
  `robots.txt` that points to it, a `<link rel="canonical">` on every indexed page, and a feed of the blog.
- **Structured data (JSON-LD):** a `Person` on the home page, with `sameAs` to LinkedIn and GitHub so search
  engines join the name to the profiles; a `BlogPosting` on each post (author, dates, language, image); a
  `BreadcrumbList` on the blog pages.
- **Previews:** `og:image` and the Twitter card on every page.
- **AI answers (GEO):** an `llms.txt` that maps the site and its posts, and a short summary at the top of each
  post, the passage an AI answer quotes.
- **Links between pages:** each post links to the posts of its series (previous and next) and to related posts,
  so no post is reached only from the blog index.
- **Off the site (the owner's steps, as a checklist in this task folder):** register the domain in Google Search
  Console and Bing Webmaster Tools and submit the sitemap; link the site from the LinkedIn profile and posts, the
  GitHub profile README and the public repos; republish posts on other platforms (dev.to, Medium) only with a
  canonical link to the original on the site.

**Decisions owned:**
- The feed's format (RSS or Atom) and what it carries.
- The summary at the top of a post: a front matter field the owner writes, or the post's subtitle; and whether
  it is corpus text (it goes into the RAG's chunks).
- What "related posts" means: same series only, or chosen by hand in the front matter.
- The `og:image` of a page with no cover yet (a default image), until F05-T12's covers exist.
- How each rule is checked in the build, so a page that loses its canonical, its JSON-LD or its sitemap entry
  fails the build.

**Decisions consumed from other tasks:**
- Whether the cover is also `og:image`, and at what size (F05-T12). The routes and `hreflang` alternates
  (zorzo-site LLD, "Routes, one language per page"). The author's photo and role (F05-T15), for the `Person` and
  the `BlogPosting`'s author.

**Blocked by:** F05-T15.

- [ ] **AC1** · Every indexed page, in English and in Portuguese, has its canonical link, is in the sitemap
  (`sitemap-index.xml`) with its alternates, and carries valid JSON-LD of its kind; the 404 pages are in neither
  (build test).
- [ ] **AC2** · `robots.txt`, the feed and `llms.txt` are served and list the current posts (build test).
- [ ] **AC3** · Every post links to the other posts of its series and to its related posts (build test).
- [ ] **AC4** · Google's Rich Results Test and a social preview validator read the home page and one post in each
  language without errors (owner's check, recorded in this task folder, after the site is live).
- [ ] **AC5** · Each indexed page's title, description and primary term, and each post's summary and related posts,
  come from the keyword research recorded in this task folder, and the owner accepted them (owner's check, recorded
  in this task folder).
