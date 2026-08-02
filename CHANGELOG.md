# Changelog

## Unreleased

- `symbols`/`search`: every emitted symbol now carries `fqn` (dotted qualified name),
  `end_line`, `signature`, and `parent_symbol_id` (nesting — method → class, inner
  function → outer function). Lays the groundwork for the persistent index
  (see `docs/technical-roadmap.md` Phase 1).
- Extraction failures now surface as errors instead of being silently dropped.
- New `knowcode index <path>` command: builds a persistent SQLite index
  (`~/.knowcode/index.db` by default, honoring `XDG_DATA_HOME`) with
  content-hash-based incremental re-indexing — unchanged files are skipped,
  changed files have their symbols replaced, deleted files are pruned.
  `entrypoints`/`revisions`/`measurements` tables are provisioned now for
  later phases (see `docs/technical-roadmap.md`).
- `search --indexed` queries that index (FTS5 when available, otherwise a
  `LIKE` fallback) instead of re-scanning the filesystem. Default `search`
  behavior (live scan, no index required) is unchanged.

## 0.1.0 (2025-07-13)

- Initial public release.
- `symbols` command — list functions, classes, and methods in files.
- `search` command — fuzzy-find symbols by name across a project.
- Tree-sitter based parsing for Python, JavaScript, TypeScript, Go, Rust, Java, C, and C++.
