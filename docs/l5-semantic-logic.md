# L5: Semantic Logic

## The Reasoning Layer

L5 moves from the "How" (Flow and Logic) to the "Why". It bridges the gap between raw code and human intent.

## First Principles: Semantic Analysis

In computer science, semantics is the study of meaning.
1. **Syntax**: `if (x == 5) { y = 10; }` (the grammar).
2. **Semantics**: "The program assigns 10 to y only when x is 5" (the meaning).

When you search for "authentication logic", an L1 tool looks for the string `authentication`. An L5 tool looks for related concepts like `login`, `token`, `JWT`, `hash`, and `password`.

## Technical Implementation

L5 uses natural language processing and vector embeddings to index the intent of code blocks. Instead of `grep`, semantic search finds relevant code even if the developer named the function `process_req` instead of `authenticate_user`.

## Best Practices

### Intent Discovery
Use L5 to map the mental model of the original developer — especially useful for legacy codebases with inconsistent naming.

### Anti-Pattern Detection
L5 can identify behavioral anti-patterns (e.g., "This function is manually parsing JSON instead of using the standard library").

## Planned Commands
- `semantic search`: Find code by its behavior or intent.
- `intent`: Extract a natural language summary of what a function does.
- `patterns`: Identify recurring behavioral patterns in a project.
