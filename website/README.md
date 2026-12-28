# Pure Astro Documentation Site (`website/`)

Static documentation site built with pure **Astro 5 Content Collections**, **Mermaid**, and **Pagefind**, reading plain Markdown directly from `../docs/` as the single source of truth.

## Local Development

```bash
# Live dev server (from repo root)
make docs-dev

# Full production build + Pagefind search index
make docs-build
cd website && pnpm run preview
```

## Adding New Notes & ADRs

Create any `.md` file under `docs/` (for example `docs/adr/`, `docs/mlops/`, `docs/llmops/`, `docs/architecture/`, or `docs/cert-notes/`) with YAML frontmatter:

```markdown
---
title: "My Note Title"
description: "Short summary shown in metadata and search."
order: 20
tags:
  - gcp-pmle
---

# My Note Title
```

Sidebar groups, table of contents, prev/next pagination, relative `.md` links, Mermaid diagrams, and Pagefind search update automatically.
