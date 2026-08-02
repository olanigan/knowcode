# KnowCode Philosophy

## The Token Waste Problem

In traditional agentic workflows, LLMs are often asked to "read the whole file" to understand a simple function call. This creates three problems:

1. **Hallucination Risk**: Large context windows dilute the attention mechanism.
2. **Economic Waste**: Reading 2000 lines to edit 5 is inefficient.
3. **Slop Coding**: Agents guess behavior because they lack deterministic maps.

KnowCode solves this by converting raw, ambiguous text into deterministic, structured data.

## The 5-Layer Stack

KnowCode treats code as a hierarchical graph of information:

### Layer 1: Atomic Symbols (AST)
Extraction of classes, functions, and imports via abstract syntax trees. Know *where* things are without reading *how* they work.

### Layer 2: Social Topography (Call Graphs)
Mapping relationships between symbols. Understand the ripple effect of a change — "who calls this?"

### Layer 3: Logical Health (CFG)
Control Flow Graphs and Cyclomatic Complexity. Identify risky, high-complexity logic before making changes.

### Layer 4: Data Provenance (DFG & Slicing)
Tracking a variable's lifecycle across the flow. "Show me only the lines that affect this specific variable."

### Layer 5: Intent Analysis (Semantics)
Behavioral pattern matching and intent discovery. Search for *behavior* (e.g., "authentication logic") rather than just strings.

## L1–L5 vs. the roadmap's Phase 1–9

The L1–L5 layers above are the product's *user-facing mental model* — they are not the same
numbering as `technical-roadmap.md`'s Phase 1–5 or `vision-roadmap.md`'s Phase 6–9, which are a
*build-order taxonomy*. They overlap but don't map 1:1, and "Phase 5" and "Layer 5 (L5)" mean
different things — worth spelling out once here so the two numbering schemes don't get conflated
in docs or marketing copy:

| Layer | What it is | Roadmap phase(s) |
|---|---|---|
| L1 — Atomic Symbols | `symbols` extraction | Shipped (Phase 0) |
| L2 — Social Topography | call graphs, "who calls this" | Phase 1 (reference graph) + Phase 2 (MCP surface) |
| L3 — Logical Health | CFG, cyclomatic complexity | Phase 3 |
| L4 — Data Provenance | def-use chains, slicing | Phase 5 (data-flow analysis) |
| L5 — Intent Analysis | embeddings/NLP semantic search | **Not currently scheduled** — see `docs/l5-semantic-logic.md` and `vision-roadmap.md`'s gap map. If revived, it belongs inside Phase 6 (feature layer) as a demand-driven addition, not a standalone phase. |

Dynamic dispatch (Phase 4) and the vision-track additions (Phase 6 feature/temporal layer, Phase 7
quality/rubric engine, Phase 8 runtime/cross-boundary, the SLM track) don't have L-layer
counterparts — they're new capability, not a re-labeling of the original 5-layer stack.

## The Context Funnel

When using KnowCode, follow the **Surgical Discovery** pattern:

1. **L1/Global**: Locate the relevant file via symbol index.
2. **L2 (Impact)**: Check what else breaks if you edit this symbol.
3. **L4 (Slice)**: Extract the lines that actually matter for the bug.
4. **Edit**: Provide the agent with the relevant lines, not the full file.
