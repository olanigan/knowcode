# L3: Logical Complexity

## The Health Layer

L3 moves from the "What" (Symbols) and "Who" (Calls) to the "How complex is this?".

## First Principles: Control Flow

A Control Flow Graph (CFG) represents all paths that might be traversed through a program during execution.
1. **Nodes**: Basic blocks of straight-line code.
2. **Edges**: Transfer of control (if/else, loops, switch, try/catch).

### Cyclomatic Complexity (M)

Formulated by Thomas J. McCabe in 1976, this metric measures the number of linearly independent paths through a program's source code.
- **Formula**: `M = E - N + 2P` (Edges, Nodes, Components).
- **Simplified**: Each decision point (if, while, for) increases the score by 1.

### Identifying Hotspots

A function with complexity > 15 is a hotspot — difficult to test, hard to reason about, and prone to errors.

## Best Practices

### Refactor-First Policy
If an agent is tasked with adding a feature to a high-complexity function (L3 > 20), the first task should be refactoring it into smaller units.

### Risk Assessment
Use L3 to decide whether a task is low complexity (junior) or high complexity (senior). This can inform which model to use.

## Planned Commands
- `complexity`: Calculate cyclomatic complexity scores for symbols.
- `cfg`: Generate a visual Control Flow Graph for a function.
- `hotspots`: Identify the most complex functions in a directory.
