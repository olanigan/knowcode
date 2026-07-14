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

## The Context Funnel

When using KnowCode, follow the **Surgical Discovery** pattern:

1. **L1/Global**: Locate the relevant file via symbol index.
2. **L2 (Impact)**: Check what else breaks if you edit this symbol.
3. **L4 (Slice)**: Extract the lines that actually matter for the bug.
4. **Edit**: Provide the agent with the relevant lines, not the full file.
