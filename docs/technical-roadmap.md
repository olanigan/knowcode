# KnowCode Technical Roadmap

*Drafted July 27, 2026. Revised August 2, 2026 to fix scope-vs-velocity risk on Phase 1 and to
make the execution order concrete. Covers the path from the current shipped surface (symbol
extraction + fuzzy search, verified against the repo README) to the full planned capability set —
reference graph, impact analysis, control flow, dynamic dispatch, data flow — with a local-first
MCP server as Phase 2 and a decision record for centralizing the server and persistence layer.
Continued by `vision-roadmap.md` (Phases 6–9 + the SLM track).*

**Positioning invariant (applies to every phase):** KnowCode is *deterministic grounding for AI
agents*, not SAST. Every analysis below is compiler-free, over-approximate where it must be, and
explicit about it. "Deterministic and over-approximate beats probabilistic and incomplete."

---

## Execution plan (near-term, concrete — read this section first)

The phase numbering below (P1…P5) is a **dependency taxonomy**, not a build queue sized to the
project's current velocity. As of this revision the shipped surface is `symbols` + `search` only
(~670 lines, 0.1.0-alpha, no persistence, no cross-file resolution). Phase 1 alone — as originally
scoped across all 8 languages — is closer to a rewrite than an increment. The milestones below are
the actual near-term plan; everything after M2 is gated on evidence, not calendar time.

| Milestone | Scope | Gate to proceed |
|---|---|---|
| **M0 — this doc** | Roadmap docs reconciled, L1–L5 ↔ P1–P9 mapping resolved (see `philosophy.md`), execution order explicit. | — |
| **M1 — P1, 2 languages** | Persistence + reference graph + impact analysis (§1 below), scoped to **Python and JS/TS/JSX/TSX only**. Go/Rust/Java/C/C++ deferred to M1.x. | P1 exit criteria (§1.3) pass on those 2 languages. |
| **M2 — P2, same 2 languages** | Local-first MCP server (stdio v1), same language scope as M1. This is the first dogfoodable, sellable artifact — it stands alone even if nothing past this ships. | P2 exit criteria pass; Claude Code (or another MCP client) answers `references`/`impact` in <2s cold start. |
| **M3 — T2-lite eval harness** *(runs in parallel with M1/M2, not after)* | Run frontier models with the M2 MCP tools against a small hand-built eval set (see `vision-roadmap.md` T2). Cheapest kill-switch in the whole program — run it as soon as any graph exists, not after Phase 7 produces "how well" facts. | Frontier models produce reliably grounded, fact-cited answers off refs/impact/hierarchy alone. |
| **M1.x — language widening** | Add Go, Rust, Java, C, C++ to the resolution ladder and MCP surface. | Only after M1–M3 validate the resolution ladder is actually useful to an agent — don't pay the 8-language tax before that's known. |
| **M4 — P6.1/P6.2 (feature + temporal layer)** *(parallel with P3, not after P5)* | Feature slicing and git-history layer — both ride the P1 index directly, no dependency on P3/P4/P5. Pulled forward from their phase-number position for exactly this reason. | Hotspot ranking matches intuition on a real repo; feature slice matches human intuition (see `vision-roadmap.md` kill-switches). |
| **P3 / P4 / P5 (CFG, dispatch, data flow)** | Unchanged from §§3–5 below, **but gated**: don't fund full depth here until M3 shows agents actually benefit from CFG/dispatch/data-flow-level precision over M1/M2's refs+impact+heuristic edges. This is the "Joern trap" the original roadmap already names as a risk (§ Sequencing sketch) — the gate makes that risk actionable instead of just noted. |
| **P7 rubric engine, P8 runtime ingestion, SLM track** | See `vision-roadmap.md`. Treated as a separate resourcing track gated on M3/T2 passing, not sequential phase work. |

**Why M4 moves ahead of P3–P5 in practice:** `vision-roadmap.md`'s own closing "Sequencing &
leverage" table already ranks P6.1/P6.2 above P7 and puts T2 in parallel with items 1–4 — this
table is that reordering applied consistently to the technical roadmap too, so nobody schedules
off the raw phase numbers.

---

## 0. Current state (verified against source, not just the README)

| Capability | Status |
|---|---|
| Symbol extraction (`symbols`) | ✅ Stable |
| Fuzzy search (`search`) | ✅ Stable |
| References / call edges | ─ Not implemented |
| Impact analysis | ─ Planned, not implemented |
| Control-flow graphs | ─ Planned, not implemented |
| Data-flow analysis | ─ Planned, not implemented |
| Dynamic dispatch resolution | ─ Not previously on roadmap (added here) |
| Persistence layer | ─ None (stateless CLI, re-parses per invocation) |
| MCP server | ─ Not implemented |

Languages implemented today: Python, JS/TS/JSX/TSX, Go, Rust, Java, C, C++ via Tree-sitter
grammars (symbol extraction only — no resolution). Stack: Python, uv, MIT.

**M1/M2 language scope note:** the table above is symbol-extraction breadth, which stays as-is.
What narrows for M1/M2 is the *resolution ladder and MCP surface* — Python and JS/TS/JSX/TSX only,
until M3 validates the approach.

---

## Dependency order (why the phases are sequenced this way)

```
 PHASE 1              PHASE 2           PHASE 3         PHASE 4          PHASE 5
 ────────────         ───────────       ─────────       ──────────       ─────────
 persistence  ──────▶ MCP server
 + reference          (serves the
   graph              graph to
    │                 agents)
    ├──▶ impact
    │    analysis
    │
    └──▶ class ─────────────────────────────────────▶ dynamic
         hierarchy                                     dispatch
                                                       (CHA/RTA)
                                        CFG per ─────────┐ │
                                        function         ▼ ▼
                                        + complexity   data flow
                                                       (needs CFG +
                                                        resolved calls)
```

Hard dependencies:
- **Dispatch needs the class hierarchy** (extends/implements edges) → must follow the reference graph.
- **Interprocedural data flow needs a call graph with dispatch resolved** → data flow lands last.
- **The MCP server needs a persistent index** to be responsive → persistence is part of Phase 1, not an afterthought.

---

## Phase 1 — Persistent index + reference graph + impact analysis

*The foundation. Converts KnowCode from "symbol lister" to "symbol graph," and from stateless re-parse to incremental index. **M1 scope: Python + JS/TS/JSX/TSX only** — see Execution plan above.*

### 1.1 Persistent index (SQLite)

Move from parse-per-invocation to a durable, incrementally updated index. Schema:

```sql
repos(id, root_path, root_hash, last_indexed)
files(id, repo_id, path, content_hash, language, mtime)
symbols(id, file_id, fqn, name, kind, signature, start_line, end_line,
        parent_symbol_id)                 -- nesting: method → class
edges(id, src_symbol_id, dst_symbol_id, kind, file_id, line, confidence)
  -- kind ∈ {calls, references, imports, extends, implements, overrides}
  -- confidence ∈ {resolved, heuristic}   -- honesty flag, see 1.2
entrypoints(id, kind, route_or_name, symbol_id, framework)   -- provisioned now, populated in P6
revisions(file_id, commit_sha, ts, author_hash)              -- provisioned now, populated in P6
measurements(symbol_id, metric, value, unit, source, captured_at, env_hash)  -- provisioned now, populated in P8
-- + FTS5 virtual table over fqn/name/signature for search
```

`entrypoints`, `revisions`, and `measurements` are added to the schema **now**, even though they
ship empty until P6/P8 — this is `vision-roadmap.md`'s own explicit instruction (join keys are
cheap to provision, expensive to retrofit); listing them here keeps the schema single-sourced in
one document instead of drifting between the two roadmaps.

Incremental update contract: `content_hash` unchanged → skip file; changed → delete file's symbols/edges, re-parse, re-insert (replace-by-file, no per-symbol diffing).

### 1.2 Reference graph

Tree-sitter gives syntax, not name binding, so resolution is layered and each edge is tagged with how it was resolved:

```
 RESOLUTION LADDER (per candidate reference)
 ────────────────────────────────────────────
 1. same-file scope match          → resolved
 2. explicit import match          → resolved
    (import X / from m import X / require / use)
 3. unique global name match       → heuristic
    (exactly one symbol with that name in repo)
 4. ambiguous (N candidates)       → heuristic, emit ALL N edges
                                     (over-approximate, never guess-drop)
```

The `confidence` column is the product's honesty mechanism: agents (and the benchmark write-up) can filter to `resolved`-only or accept the over-approximation, and the docs say so plainly.

New CLI verbs:

```
knowcode index <path>            # build/refresh the persistent index
knowcode refs <symbol>           # inbound references (who uses X)
knowcode calls <symbol> [--out|--in] [--depth N]
knowcode hierarchy <class>       # extends/implements tree
```

### 1.3 Impact analysis (first consumer of the graph)

```
knowcode impact <symbol> [--depth N] [--tests-only]
```

- Blast radius = transitive inbound closure over `calls|references|overrides` edges.
- `--tests-only` intersects the radius with test files (path heuristics per language) → test-impact selection.
- Zero-inbound-edge query → dead/orphan symbol report (`knowcode orphans`).

**M1 exit criteria (revised — 2-language scope):** `refs`/`impact` correct on KnowCode's own repo
(Python) + one ≥50-file TypeScript/JS repo; incremental re-index of a 1-file change < 1s; every
emitted edge carries a confidence tag.

**M1.x exit criteria (language widening, gated on M3):** same bar repeated per added language
(Go, Rust, Java, C, C++) before that language's resolution ladder is considered shipped.

---

## Phase 2 — Local-first MCP server

*Serve the Phase 1 graph to any MCP client (Claude Code, Cursor, custom crews) with zero cloud dependency. This phase also fixes the centralization/persistence decisions — see the decision record below. **M2 scope: same 2 languages as M1.***

### 2.1 Tool surface

```
 MCP TOOLS (v1)                       maps to
 ─────────────────────────────        ────────────────
 list_repos()                         registry
 list_symbols(repo, path?)            symbols
 search(query, fuzzy=true)            FTS5 search
 get_symbol(fqn)                      symbol + signature + span
 references(fqn, confidence?)         edges (inbound)
 calls(fqn, direction, depth)         graph traversal
 impact(fqn, depth, tests_only)       impact analysis
 hierarchy(fqn)                       class tree
```

Design rule: every tool returns the same JSON shapes the CLI's `--json` mode emits — one serialization layer, two transports.

### 2.2 Transport model

```
 v1 (ship this):  stdio MCP, spawned per client
   client ──spawn──▶ knowcode mcp ──reads──▶ shared SQLite index
   • zero daemon management, zero ports, zero auth surface
   • SQLite WAL mode makes concurrent read-mostly access safe
     across several spawned instances

 v2 (only if needed):  single local daemon
   clients ──HTTP/unix socket (localhost)──▶ knowcoded ──▶ SQLite
   • justified when: file-watch freshness, cross-client cache,
     or >3 concurrent heavy clients appear in practice
   • NOT justified pre-emptively — daemons are an ops tax
```

### 2.3 Freshness

- v1: `index --stale-check` on MCP server start (fast content-hash sweep; only changed files re-parse).
- v2 (optional flag, not default): `knowcode watch` file-watcher keeping the index hot.

**Exit criteria:** Claude Code and one other MCP client answer `references`/`impact` queries against ≥2 repos from a cold start in <2s; no daemon required.

---

## Decision record — centralizing the MCP server & persistence layer

*The question: where does the index live, and where does the server run? Options evaluated against KnowCode's stated identity: local-first, zero-config, deterministic, no runtime dependencies. Unchanged from the July 27 draft — this section held up under review.*

### Persistence layer options

```
 OPTION                          ZERO-CONFIG  MULTI-REPO  ISOLATION  PORTABILITY  VERDICT
 ─────────────────────────────────────────────────────────────────────────────────────────
 A. ~/.knowcode/ global SQLite       ✅✅         ✅✅         ~          ✅        ★ CHOSEN
    (one DB, repos namespaced
     by root-path hash)
 B. per-repo .knowcode/ dir          ✅           ─          ✅✅        ✅✅       partial adopt
    (index lives inside repo)
 C. Docker volume                    ❌           ✅          ✅✅        ~         rejected (default)
 D. XDG dirs                         ✅✅         ✅✅         ~          ✅        fold into A
    (~/.local/share/knowcode)
 E. Postgres / server DB             ❌           ✅✅         ✅         ❌        out of scope
```

**A — `~/.knowcode/` global SQLite (chosen default).**
- One `index.db`; every repo registered by `sha256(realpath(root))` → the MCP server's `list_repos()` is a single query, and cross-repo search comes for free.
- Matches the Homestead precedent exactly (single SQLite registry) — suite-level consistency, and the future Homestead↔KnowCode join key story stays clean.
- Layout:

```
 ~/.knowcode/
   config.toml          # grammar paths, ignore globs, per-repo overrides
   index.db             # SQLite, WAL mode
   grammars/            # vendored tree-sitter grammars (versioned)
   logs/
```

- Concession to correctness: honor `XDG_DATA_HOME`/`XDG_CONFIG_HOME` when set (option D folded in); `~/.knowcode/` remains the visible default because discoverability beats purity for a dev tool.

**B — per-repo `.knowcode/` (adopted as an override, not the default).**
- `knowcode index --local` writes the index inside the repo. Use cases: monorepo teams wanting the index cache in CI artifacts; air-gapped review bundles ("ship the repo *with* its symbol graph").
- Not the default because: pollutes repos (needs `.gitignore` etiquette), fragments the multi-repo view the MCP server exists to provide, and N repos = N DB connections.

**C — Docker (rejected as default, kept as a distribution artifact).**
- What it would look like: `docker run -v $REPO:/work knowcode index /work`, index in a named volume, MCP over a published port.
- Why it loses as the default: (1) contradicts zero-config local-first — the tool's entire pitch is "no runtime dependency," and requiring a container runtime to read your own code is self-defeating; (2) bind-mount filesystem semantics (macOS/Windows) make file-watching and mtime checks unreliable — precisely the operations Phase 1 depends on; (3) MCP stdio transport across a container boundary is awkward (docker exec plumbing) vs. trivial natively.
- Where it survives: a published image as a *distribution/CI convenience* (pin grammars + Python in one artifact, run in pipelines), and as the packaging for the future team/central deployment (Phase 6). Docker is how KnowCode ships to servers, not how it runs on a workstation.

### Server centralization options

```
 MODEL                        LATENCY  FRESHNESS  OPS BURDEN  WHEN
 ──────────────────────────────────────────────────────────────────────
 1. stdio-per-client            ✅✅       ~ (on-start   none      v1 default
    (spawned, shared DB)                  sweep)
 2. localhost daemon            ✅✅      ✅✅ (watch)   low       v2, on demand
    (unix socket / HTTP)
 3. LAN/team server             ✅        ✅✅          medium    Phase 6 (team)
    (Docker-packaged, auth'd)
 4. edge-deployed index         ~         ─ (push-     low       separate track:
    (CF Worker + D1, push sync)           based)                 knowcode-edge
```

Decision: **ship 1, design schema so 2 and 3 need no migration** (same SQLite file behind a daemon; same schema behind Postgres if a team server ever demands it). Model 4 — the Cloudflare push-index architecture (local parse → symbol-only delta sync → D1 → remote MCP) — is a *separate deliverable* (`knowcode-edge`), not this roadmap's persistence layer: it serves the "publicly reachable demo" goal, while `~/.knowcode/` serves the daily-driver goal. Both read the same normalized symbol/edge schema, so the local index is the single source of truth and the edge is a projection of it.

---

## Phase 3 — Control-flow graphs + complexity metrics

*Per-function CFGs from Tree-sitter syntax. Prerequisite for data flow; independently useful for complexity. **Gated on M3 (see Execution plan) — do not fund full depth until the eval harness shows agents need this precision.***

- Build basic blocks + edges from language-specific control constructs (if/loops/try/match/return/break/continue) via per-language Tree-sitter queries. No compiler IR — statement-level CFG is sufficient for agent grounding.
- Deliverables:
  - `knowcode cfg <fqn> [--dot|--json]` — per-function CFG export.
  - `knowcode complexity <path>` — cyclomatic complexity (edges − nodes + 2 per function), nesting depth, statement counts. Deterministic "which functions are risky to auto-edit" signal for agents.
- Explicit non-goals: interprocedural CFG stitching, exception-flow precision beyond try/except boundaries.

**Exit criteria:** CFGs validated against hand-drawn graphs for ~20 fixture functions across 3 languages; complexity numbers match `radon` (Python) within ±1 on a sample corpus.

---

## Phase 4 — Dynamic dispatch resolution (CHA → RTA)

*The call graph's honesty upgrade: `x.foo()` edges resolved through the class hierarchy instead of name-matching alone. **Gated on M3, same as Phase 3.***

### Approach ladder (each rung is shippable alone)

```
 RUNG                          RESOLVES                        PRECISION
 ─────────────────────────────────────────────────────────────────────────
 1. CHA (Class Hierarchy       x.foo() → every foo() in the    over-approx,
    Analysis)                  declared/inferable type's        sound-ish
                               subtree (extends/implements
                               edges from Phase 1)
 2. RTA (Rapid Type            prune CHA targets to classes    tighter
    Analysis)                  actually instantiated in the
                               indexed corpus
 3. Local type hints           use annotations (Python type    tightest,
    (static langs + typed py)  hints, TS types, Go/Rust/Java   partial
                               declared types) when present    coverage
```

- Every dispatch edge carries `confidence: {cha, rta, typed}` — extending the Phase 1 honesty flag, letting agents choose their precision/recall tradeoff per query.
- Language reality check: Java/Go/Rust/TS resolve well (declared types); untyped Python/JS stay at CHA/RTA over-approximation — documented, not hidden. Duck-typed calls with no hierarchy evidence remain name-match `heuristic` edges from Phase 1; dispatch analysis never silently drops them.
- Deliverable: `knowcode calls --resolve-dispatch` + `impact` automatically using resolved edges.
- Explicit non-goals: flow-sensitive type inference, reflection/metaprogramming resolution, runtime profiling. That is Joern/CodeQL territory; the README says so.

**Exit criteria:** on a fixture repo with known hierarchies, CHA finds 100% of true dispatch targets (soundness on fixtures); RTA reduces CHA's target sets measurably; typed-language edges match IDE go-to-implementation on samples.

---

## Phase 5 — Data-flow analysis (scoped)

*Last, because it consumes both CFGs (Phase 3) and dispatch-resolved calls (Phase 4). Scoped to agent-useful queries, not taint-analysis parity. **Gated on M3, same as Phases 3–4.***

**Naming note:** this is data-flow analysis (def-use chains, may-flow tracing) — distinct from
`docs/l5-semantic-logic.md`'s "L5" (embeddings/intent search). The two roadmaps' phase numbers and
the product's original L1–L5 layer numbers are two different scales; see `philosophy.md` for the
reconciled mapping.

- **5.1 Intra-procedural def-use chains:** per-function reaching-definitions over the Phase 3 CFG. Answers "where does this variable get its value / where is it read." Deliverable: `knowcode dataflow <fqn> --var <name>`.
- **5.2 Interprocedural summaries (bounded):** argument→parameter and return→call-site linking across `resolved`/`typed` call edges only, bounded depth. Answers "does the value from `parse_input` reach `execute_query`" as a *may-flow* answer with an explicit path.
- **5.3 Non-goals, stated in the README:** alias analysis, container/field sensitivity, sanitizer modeling, full taint tracking. KnowCode answers *may-flow with a shown path*; it does not adjudicate exploitability.

**Exit criteria:** def-use correct on fixture suite; one honest end-to-end demo tracing a value across 3 functions in 2 files, with the path printed.

---

## Phase 6 (outlook) — Team/central deployment

*Not scheduled; recorded so earlier decisions don't foreclose it.* The Docker image from the persistence decision becomes the packaging for a shared LAN/team index server (model 3): same schema, optional Postgres backend, token auth, read-only MCP for CI agents and review bots. The `knowcode-edge` push-index track covers the public/demo variant of the same idea.

---

## Cross-phase invariants

1. **Every edge carries provenance** (`resolved | heuristic | cha | rta | typed`) — the confidence flag is the product's core credibility mechanism and the thing SAST tools don't give agents cheaply.
2. **Over-approximate, never silently drop.** Ambiguity produces more edges, not guessed edges.
3. **One schema, many surfaces.** CLI `--json`, MCP tools, and any future edge projection serialize the same shapes.
4. **README tracks reality.** Each phase's ship updates the status table; "planned" items that aren't scheduled get moved to explicit non-goals. A short roadmap visibly being executed beats a long one that isn't.
5. **Zero runtime dependencies on the workstation path.** SQLite + Python + vendored grammars; Docker and daemons are opt-in projections, never prerequisites.

---

## Sequencing sketch (effort-relative, not calendar commitments)

```
 Phase:     P1 index+graph   P2 MCP    P3 CFG    P4 dispatch   P5 dataflow
 Effort:    ████████         ███       █████     ██████        ████████
 Unlocks:   refs, impact,    agent     complex-  honest call   def-use,
            orphans, tests   surface   ity       graph         may-flow
 Risk:      resolution       stdio     per-lang  untyped-lang  scope creep
            heuristics       concur-   query     precision     (the Joern
            quality          rency     coverage  ceiling       trap)
```

P1+P2 together are the near-term center of gravity: they produce the agent-facing product (graph-grounded MCP) and the benchmark's third arm (control vs. symbol-grounded vs. graph-grounded), **now formalized as M1/M2 above, scoped to 2 languages**. P3–P5 deepen the moat; each is independently shippable and independently demo-able — but per the Execution plan, none of them is funded past a prototype until M3 says the depth is worth it.
