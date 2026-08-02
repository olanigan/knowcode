# L5: Semantic Logic

> **Status: not currently scheduled.** This layer (embeddings/NLP-based intent search) does not
> appear in `technical-roadmap.md` (Phases 1–5, which end at data-flow analysis) or
> `vision-roadmap.md` (Phases 6–9 + SLM track). It's recorded here as part of the original 5-layer
> product vision; if it's revived, the roadmap gap map places it inside Phase 6 (feature layer) as
> a demand-driven addition rather than a numbered phase of its own. See `docs/philosophy.md` for
> the full L-level ↔ roadmap-phase mapping — note in particular that this "L5" is unrelated to the
> technical roadmap's "Phase 5," which is data-flow analysis.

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
