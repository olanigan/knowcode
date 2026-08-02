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
- `knowcode index` now also extracts call sites and resolves same-file calls
  into the `edges` table — the reference graph's resolution ladder, rung 1
  only (`docs/technical-roadmap.md` §1.2): a callee name matching exactly one
  same-file symbol is `resolved`, matching more than one is `heuristic` (all
  candidates get an edge — never silently dropped), matching zero produces
  no edge yet. Cross-file resolution (imports, rungs 2+) is a later PR.
- New `knowcode refs <symbol>` — inbound references/calls to a symbol.
- New `knowcode calls <symbol> [--direction out|in] [--depth N]` — call
  graph traversal, transitively up to `--depth` hops.
- Both new commands require `knowcode index` to have been run first, and
  report ambiguous symbol names (multiple same fqn-less matches) rather than
  silently picking one.

## 0.1.0 (2025-07-13)

- Initial public release.
- `symbols` command — list functions, classes, and methods in files.
- `search` command — fuzzy-find symbols by name across a project.
- Tree-sitter based parsing for Python, JavaScript, TypeScript, Go, Rust, Java, C, and C++.
