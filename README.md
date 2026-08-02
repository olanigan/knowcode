# KnowCode

**Deterministic, token-efficient codebase understanding for AI agents and developers.**

KnowCode is a CLI tool that extracts structured code intelligence from source code using [Tree-sitter](https://tree-sitter.github.io/tree-sitter/). It produces deterministic, JSON-serializable output designed for programmatic consumption by AI coding agents — no LLM required.

## Motivation

AI coding agents need fast, accurate code understanding. Traditional approaches rely on LLM calls for every query — expensive, slow, and non-deterministic. KnowCode uses static analysis to give agents the same information instantly.

## Installation

```bash
# Install with uv (recommended)
uv tool install knowcode

# Or with pip
pip install knowcode

# Install language grammars for parsing
uv sync
```

## Quick Start

```bash
# List all symbols in a directory
knowcode symbols /path/to/project

# Search for a symbol by name
knowcode search "MyClass" /path/to/project

# JSON output for programmatic use
knowcode symbols /path/to/project --json
```

## Commands

| Command | Description | Status |
|---------|-------------|--------|
| `symbols` | Extract all symbol definitions (functions, classes, methods) | Stable |
| `search` | Fuzzy-find symbols by name across a codebase (`--indexed` to query the persistent index instead of scanning live) | Stable |
| `index` | Build/refresh the persistent SQLite index for a repo, incrementally | New |
| `refs` | Inbound references to a symbol (who calls/uses it) | New — same-file resolution only |
| `calls` | Call graph traversal from (or into) a symbol, `--direction out\|in --depth N` | New — same-file resolution only |

## Supported Languages

Python, JavaScript, TypeScript, JSX/TSX, Go, Rust, Java, C, C++.

Each language requires its Tree-sitter grammar package:
```bash
uv add --dev tree-sitter-python    # for Python
uv add --dev tree-sitter-javascript # for JS/TS
# etc.
```

## Output Example

```
src/main.py (python)
  f main (line 10)
  C Config (line 25)

src/app.ts (typescript)
  f render (line 5)
  C AppComponent (line 12)
```

## Project Status

KnowCode is in early development. It currently supports symbol extraction and search. Impact
analysis, complexity metrics, control-flow graphs, and data-flow analysis are planned.

See [`docs/technical-roadmap.md`](docs/technical-roadmap.md) for the concrete near-term plan
(persistence + reference graph, scoped first to Python and JS/TS, then an MCP server — see its
"Execution plan" section) and [`docs/vision-roadmap.md`](docs/vision-roadmap.md) for the longer
path (feature/quality layers, and a gated SLM track). [`docs/philosophy.md`](docs/philosophy.md)
maps the product's L1–L5 mental model onto the roadmap's phase numbering.

## License

MIT
