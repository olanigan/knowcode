# L1: Structural Atoms

## The Atomic Layer

Layer 1 (L1) is the foundation of codebase intelligence — lexical analysis and parsing.

## First Principles

Most tools treat code as lines of text. Code is a tree of symbols that happens to have a textual representation.

When KnowCode scans a file, it identifies:
1. **Symbols**: Names of functions, classes, and variables.
2. **Ranges**: The exact line/column where a symbol begins and ends.
3. **Scopes**: Hierarchical parent-child relationships.

## Technical Implementation: Tree-Sitter

KnowCode uses Tree-Sitter, an incremental parsing library, to build an Abstract Syntax Tree (AST).

### Why AST over Grep?
- **Grep**: `grep "def process"` finds the definition but also comments, log strings, and nested usage.
- **Tree-Sitter (L1)**: Asks the parser for all nodes of type `function_definition` and their `name` identifiers.

### Example: Python Symbol Extraction
```python
def process_data(data):  # L1 sees: function_definition (name: process_data)
    result = []
    return result
```

## Best Practices

### Symbol-First Search
Before reading a file, run `knowcode symbols`:
- The agent sees a JSON summary instead of the full file.
- The agent identifies the target function's location and reads only the relevant lines.

### Context Injection
Use L1 to "X-ray" the project:
- `knowcode symbols project/` gives map-level awareness with minimal tokens.
