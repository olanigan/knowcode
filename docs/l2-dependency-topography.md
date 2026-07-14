# L2: Dependency Topography

## From Atoms to Topography

If L1 is the periodic table of your codebase (atoms in isolation), L2 is the molecule (how those atoms bond).

## First Principles: Graph Theory

A codebase is best represented as a directed graph:
1. **Nodes**: Symbols (functions, classes).
2. **Edges**: Calls or imports (A calls B).

When you edit a function, you are not just changing text — you are changing a node in a graph.
- **Forward Analysis (Calls)**: "What does this function use?"
- **Backward Analysis (Impact)**: "Who uses this function?"

## Technical Implementation

L2 builds a cross-file map of all function calls and module imports. Impact analysis prevents agents from making local changes with global consequences.

## Best Practices

### Reverse Search (Who calls this?)
Never let an agent refactor a function signature without running an impact scan. A rename that updates the definition but misses 15 calls in 4 files is a classic failure mode.

### Orphan/Dead Code Detection
L2 can find unreachable nodes — functions never called by any entry point. This is the first step in high-quality refactoring.

## Planned Commands
- `calls`: Find all outgoing references from a file/symbol.
- `impact`: Find all incoming references ("who calls me?").
- `importers`: Find all files that import a specific module.
