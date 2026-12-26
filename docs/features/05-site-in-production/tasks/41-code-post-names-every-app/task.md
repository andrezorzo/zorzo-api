# 41: The code post names every app

**Status:** to do

**What to build:** The corpus posts `understanding-the-code-request-en.md` and `-pt.md`
(`domains/zorzo/src/domain_zorzo/corpus/`) describe the repository as "four apps built into three images", and
their list of what imports the core package doesn't have the backup app, which F05-T04 added (`apps/backup`, its own
image target). A visitor who asks the agent how the code is organized gets the old count. Update both posts to what
the repository has, keeping their line references right, and run the ingest's checks on them.

**Decisions owned:** the wording in both languages.

**Decisions consumed from other tasks:** the backup app and its image (04).

**Blocked by:** 04 Data and backups on R2.

- [ ] **AC1** · Both posts name every app and image the repository builds and every package that imports the core,
  and each line reference points to the line it names (checked by the corpus tests).
