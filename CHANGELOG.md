# Changelog

## Unreleased

- `symbols`/`search`: every emitted symbol now carries `fqn` (dotted qualified name),
  `end_line`, `signature`, and `parent_symbol_id` (nesting — method → class, inner
  function → outer function). Lays the groundwork for the persistent index
  (see `docs/technical-roadmap.md` Phase 1).
- Extraction failures now surface as errors instead of being silently dropped.

## 0.1.0 (2025-07-13)

- Initial public release.
- `symbols` command — list functions, classes, and methods in files.
- `search` command — fuzzy-find symbols by name across a project.
- Tree-sitter based parsing for Python, JavaScript, TypeScript, Go, Rust, Java, C, and C++.
