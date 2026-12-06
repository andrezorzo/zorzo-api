---
doc_key: project-prosa-en
title: prosa — semantic search over technical PDFs
kind: repo
lang: en
authority: 2
source_url: https://github.com/andrezorzo/prosa
updated: 2026-11-28
reviewed_by_owner: true
status: paused
---
# prosa — semantic search over technical PDFs

prosa is a personal project of André's: semantic search for technical documents (Brazilian NBR norms,
project specifications, plant documentation) that answers with section-level citations. Engineers spend
hours doing Ctrl+F across PDFs; prosa lets them ask in plain language and get back the exact section and
page number. The code is public on GitHub at github.com/andrezorzo/prosa.

## Two modes

- **QA:** a specific question gets a direct answer with citations, for example the minimum concrete
  strength in a norm, cited as article, document and page.
- **Research:** a broad topic gets a structured report listing everything the documents say about it,
  grouped by section, such as every effluent in a plant specification and how it is treated. It suits
  audits, compliance surveys and gap analysis.

## How it works

- **Ingest:** PDFs are extracted with Docling, which keeps tables, reading order and section structure;
  Marker-PDF takes over as a fallback for scanned PDFs. Text is split into token-based chunks with metadata
  per chunk (section title, article number for norms, page range, document type). Chunk ids are a SHA-256
  of the file name and text, so ingesting the same document again is safe.
- **QA pipeline:** the question is reformulated into three search variations, the top chunks of each are
  retrieved and deduplicated, one model call reranks them down to five, and the answer is written with
  citations.
- **Research pipeline:** the topic is expanded into 8 to 10 related terms, every chunk above a similarity
  threshold is retrieved, deduplicated and capped, and a report is written grouped by section.
- **MCP server:** prosa can also run as an MCP server exposing two tools (search and list documents), so an
  AI assistant does the reasoning and calls prosa only for retrieval.

## Stack

Python, ChromaDB as the vector store (in Docker), Docling and Marker-PDF for extraction, OpenAI
text-embedding-3-small and GPT-4o-mini by default, with Ollama as a local alternative for embeddings and
the language model (for offline use, or when documents can't leave the machine). The repository has a
pytest suite that needs no external services.

## Status

prosa is an early-stage project. The repository was created in May 2026 and is public on GitHub, with no
license defined. Work on it is not ongoing, and André may resume it someday.
