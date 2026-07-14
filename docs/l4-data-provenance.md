# L4: Data Provenance

## The Flow Layer

L4 moves from logical branches (L3) to the lifecycle of data. It tracks how a specific variable flows through the system.

## First Principles: Data Flow Analysis

A Data Flow Graph (DFG) represents the dependencies between variables in a program.
1. **Definitions (Def)**: Where a variable is created or assigned.
2. **Uses (Use)**: Where a variable is read or referenced.

### Program Slicing

Formulated by Mark Weiser in 1981, program slicing extracts only the subset of lines that affect a specific variable at a specific point.
- **Backward Slice**: "What affected the value of `x` at line 50?"
- **Forward Slice**: "If I change `x` at line 10, what else is affected?"

## Technical Implementation

L4 uses the AST (L1) and Control Flow (L3) to perform slicing. If a bug occurs in a 500-line function because `user_id` is null, slicing gives the agent only the lines that touch `user_id`.

## Best Practices

### Token Budgeting
Slicing is the ultimate token-saving tool — it reduces context from file-level to variable-level.

### Taint Analysis
Use L4 to track untrusted data (e.g., user input) from a source (API endpoint) to a sink (database query). This is the foundation of security analysis.

## Planned Commands
- `flow`: Generate a Data Flow Graph for a variable.
- `slice`: Extract the minimal code that affects a variable.
- `trace`: Track a variable's evolution across multiple function calls.
