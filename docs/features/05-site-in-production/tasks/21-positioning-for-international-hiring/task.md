# 21: The site answers an international recruiter's first questions

**Status:** in progress

**What to build:** An outside review of the site (2026-12-17) found four places where the home page and the corpus
make a US or European recruiter work harder than needed. The owner kept all four (2026-12-17). The page and the
corpus change together, so the assistant never contradicts the page:

- **Hiring facts at the top:** below "Working remotely with US-based teams since 2006", one line with the time zone
  (GMT-3, overlap with US East and Central), the English level (fluent, C1, as on LinkedIn) and the hiring model
  (remote contracts, B2B or contractor, in USD or EUR, long-term or short projects and freelance; not employment).
- **Leadership framed by what he is:** the FAQ answer on leadership starts from the senior individual contributor's
  real scope (systems owned end to end, with the corpus's facts) and ends with the absence of a manager title,
  without apology. No claim the corpus doesn't support (no "Staff", "mentored" or "led reviews" unless the owner
  confirms the fact).
- **AI in production before the courses:** "Why AI, and what he studies" leads with the AI work running in
  production (the MCP server at Titan Shark, this site's RAG and its evals, the agent workflow), and the degree and
  postgraduate courses follow as continued study.
- **A clear offer in the contact section:** two lines on how to hire him: long-term remote contracts (senior
  Python and AWS backend, AI infrastructure, MCP and agent backends) and short projects (architecture review,
  legacy-to-cloud migration, production RAG or agent pipelines), freelance included.
- **Available now:** the Titan Shark contract ended on 2026-11-30 (owner, 2026-12-17), so the career strip and the roles list stop
  showing it as current ("present", the `now` segment), the page says he is available for a new contract, and the
  page and the corpus tell one Titan Shark story (owner, 2026-12-17): a part-time contract from March 2024, after
  Alert Logic; Aleo from 2024 to 2025, with 20 to 30 hours a month kept on Titan Shark; full-time at Titan Shark from the end of the Aleo contract (2025) to
  2026-11-30. Today the page shows Titan Shark only from 2025 and the corpus only from March 2024.

**Decisions owned:**
- The wording of every changed text, in both languages, approved by the owner before the code (the facts above
  are his; the phrasing is proposed in the plan).
- Which corpus documents carry each fact, so the assistant's answers match the page.

**Decisions consumed from other tasks:** none.

**Blocked by:** none.

- [ ] **AC1** · The hiring line shows below the remote-work line in both languages, checked in the build tests and
  in the owner's visual and text check.
- [ ] **AC2** · The leadership answer, the AI section and the contact section read as the owner approved, in both
  languages, checked in the owner's text check.
- [ ] **AC3** · The corpus states the same facts as the page (time zone, English, hiring model, leadership scope,
  the Titan Shark and Aleo dates, availability), checked by the corpus tests.
- [ ] **AC4** · No role shows as current, and the page says he is available for a new contract, in both
  languages, checked in the build tests and in the owner's visual check.
