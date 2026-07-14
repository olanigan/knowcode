---
name: knowcode
description: Use for deterministic, token-efficient codebase understanding via static analysis. Extract symbols, search for code elements, and analyze code structure across Python, JS/TS, Go, Rust, Java, C, and C++ projects. Faster and cheaper than LLM-based code analysis.
license: MIT
compatibility: opencode
metadata:
  source: https://github.com/long-ai-git/knowcode
  languages: "python,javascript,typescript,go,rust,java,c,cpp"
  analysis-layers: "L1-symbols,L2-dependency,L3-complexity,L4-provenance,L5-semantic"
---

# KnowCode

Deterministic, token-efficient codebase understanding for AI agents and developers.

## When to Use

Use KnowCode when you need fast, deterministic code understanding **without calling an LLM**:

- Scanning a codebase to discover symbols (functions, classes, interfaces)
- Searching for where a specific symbol is defined
- Understanding code structure before editing
- Building context for other agent tasks

Do **not** use KnowCode for: questions about code semantics, debugging runtime behavior, or anything requiring natural language reasoning about code intent.

## Prerequisites

- Python >= 3.12
- KnowCode installed via `uv tool install knowcode` or `pip install knowcode`
- Tree-sitter grammar packages installed for the languages you're analyzing

Verify installation:

```bash
knowcode --help
```

## Commands

### `knowcode symbols [path]`

Extract all symbol definitions (functions, classes, methods, structs, enums, interfaces, types) from a file or directory.

```bash
# Scan current directory
knowcode symbols

# Scan specific path
knowcode symbols /path/to/project

# JSON output for programmatic use
knowcode symbols /path/to/project --json
```

Text output format:
```
src/main.py (python)
  f main (line 10)
  C Config (line 25)
  m parse_config (line 30)

src/app.ts (typescript)
  f render (line 5)
  C AppComponent (line 12)
  I AppProps (line 8)
```

JSON output keys per file: `file`, `language`, `symbols[]` (each with `name`, `kind`, `line`).
Symbol kinds: `function`, `class`, `method`, `struct`, `enum`, `type`, `interface`, `constructor`, `impl`.

### `knowcode search <query> [path]`

Fuzzy-find symbols by name across a codebase. Case-insensitive substring match on symbol names.

```bash
# Search for symbols matching "Config" in current directory
knowcode search Config

# Search in specific path with JSON output
knowcode search "Database" /path/to/project --json
```

## Supported Languages

| Language | Extensions |
|----------|-----------|
| Python | `.py` |
| JavaScript | `.js`, `.jsx` |
| TypeScript | `.ts`, `.tsx` |
| Go | `.go` |
| Rust | `.rs` |
| Java | `.java` |
| C | `.c`, `.h` |
| C++ | `.cpp`, `.hpp` |

## Integration with Agent Workflows

### Context gathering before editing
Before making edits to a codebase, gather structural context first:

```bash
knowcode symbols /project/src --json
```

Use the output to identify relevant files and symbol locations before reading or editing them. This avoids LLM token waste on irrelevant files.

### Searching before refactoring
Before renaming or refactoring, verify symbol existence and location:

```bash
knowcode search "OldClassName" /project
```

### Combining with other tools
- Pipe JSON output to `jq` for filtering: `knowcode symbols . --json | jq '.[].symbols[] | select(.kind == "class")'`
- Use `--json` to feed structured data into bash scripts

## Analysis Layers

KnowCode supports multiple analysis layers beyond symbol extraction, described in `docs/`:

- **L1 - Structural Atoms**: Symbol extraction (implemented)
- **L2 - Dependency Topography**: Import/call graph analysis (planned)
- **L3 - Logical Complexity**: Cyclomatic complexity, branch analysis (partially implemented via `complexity` queries)
- **L4 - Data Provenance**: Data flow tracking (planned)
- **L5 - Semantic Logic**: High-level semantic patterns (planned)

For complex analysis tasks beyond basic symbol extraction, check which layers are available and use the appropriate command. If a layer is not yet implemented, fall back to other code analysis approaches.

## Error Handling

- **No matching files**: Returns "No files with supported extensions found in: {path}" - check that the path has supported file extensions
- **Unsupported extension**: Returns an error per unsupported file but continues scanning others
- **Missing grammar**: If a Tree-sitter grammar is not installed, KnowCode skips files for that language. Install via `uv add --dev tree-sitter-<language>`
- **Parse errors**: Returns per-file with `[Error]` prefix; other files are unaffected
