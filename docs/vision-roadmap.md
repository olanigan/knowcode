# KnowCode Vision Roadmap — Phases 6–9 + SLM Track

*Drafted July 27, 2026. Revised August 2, 2026: the "Sequencing & leverage" table (originally at
the bottom) is promoted to the top and marked authoritative — the Phase 6/7/8/9 numbers below it
are a taxonomy of what could be built, not the order to build it in. T2 (eval harness) is pulled
forward to run immediately after `technical-roadmap.md`'s M1/M2, not after Phase 7 produces "how
well" facts. Continuation of `technical-roadmap.md` (Phases 0–5: index, reference graph, MCP
server, CFG, dynamic dispatch, data flow). This document covers the path from "symbol graph with
analyses" to the ultimate goal:*

> **A deterministic code-understanding layer that provides token-efficient, verifiable feedback for brownfield and greenfield delivery — powerful and well-scoped enough that a 3–9B SLM post-trained on top of it becomes a local/private workstation agentic coding assistant that can tell agents and humans how well any feature, endpoint, or component is implemented and how it performs.**

---

## Authoritative execution order (read this before the phase list)

This is the same leverage-ranked list from the bottom of the July 27 draft, promoted here so it
governs planning instead of being discovered after reading nine phases of taxonomy. Cross-refs to
`technical-roadmap.md`'s milestones added.

| Order | Item | Size | Depends on | Status / gate |
|---|---|---|---|---|
| — | M1/M2 (P1 2-lang + P2 MCP) | — | — | See `technical-roadmap.md`. Everything below assumes these exist. |
| 1 | **T2-lite eval harness** | S | M1+M2 | ★ **Moved earlier.** Run as soon as M2 ships — do not wait for P7 facts. Cheapest kill-switch in the whole program. |
| 2 | P6.1 feature slicing | S | P1 | Unlocks the vocabulary agents/humans actually use. No P3–P5 dependency — can run in parallel with them. |
| 3 | P6.2 temporal/git layer | S | P1 | Brownfield signal, no deps beyond `.git` + P1. |
| 4 | P7.1 test-linkage + errors | M | P1, P3 | Core "how well" facts — this one *does* need P3 (CFG), unlike P6. |
| 5 | P7.2 rubric engine | M | P7.1 | Facts → verdicts. |
| 6 | T3 data generators | M | T1, T2-lite passing | Only after the harness passes — see Kill-switches. |
| 7 | P8.1 runtime ingestion | L | design partner | Schema provisioned in P1 now (see `technical-roadmap.md` §1.1); build deferred until real traces exist. |
| 8 | T4 post-training | L | T2, T3 | First checkpoint. Separate resourcing track — see below. |
| 9 | P8.2 cross-boundary graph | M | demand | Incremental, config/SQL/API-contract extraction only. |
| 10 | T5 suite serving | M | T4 | The closing demo (Homestead serves, KnowCode grounds, the suite's governance layer governs). |

**Why T2-lite moves to position 1:** the original draft correctly identifies T2 as "the cheapest
kill-switch in the whole program" but sequences it after P1+P2 in the *phase* list, which reads as
"after Phase 2." It should mean "as soon as anything queryable exists" — running frontier models
against M1/M2's `refs`/`impact`/`hierarchy` tools tells you whether the grounding premise holds
*before* any of Phases 6–8 are built, not just before the SLM is trained. If it fails, P7's rubric
engine and P8's ingestion still have value for human-facing tooling, but the SLM-track resourcing
decision below should not wait for them.

---

## The two-product framing (governs everything below)

```
 PRODUCT 1: FACT LAYER                 PRODUCT 2: JUDGMENT LAYER
 (Phases 1–8, deterministic)           (SLM Track, probabilistic
                                        but grounded)
 ─────────────────────────             ─────────────────────────
 Verifiable facts about code:          A small model that CALLS the
 graph, tests, error paths,            fact layer via MCP tools and
 history, measurements, rubric         renders assessments where
 scores                                every claim cites a fact

 ══════════════════════════════════════════════════════════════
 INVARIANT: the SLM never needs to BE deterministic — it needs
 to be GROUNDED in a deterministic substrate it cannot
 hallucinate past. Facts are checkable; judgments are auditable.
 ══════════════════════════════════════════════════════════════
```

**⚠️ CRITICAL — scope boundary with the suite's governance layer.** *(Referred to here generically — it's a separate, not-yet-public sibling project in the same suite; name withheld from this public doc.)* "Agentic coding OS" responsibilities (scheduling, policy enforcement, sprint lifecycle, approvals) belong to that layer, not KnowCode. KnowCode is the OS's *filesystem and sensors*; the SLM is its *resident analyst*. Blurring this boundary bloats the SLM's task surface beyond what 3–9B can master and duplicates the governance layer's job. Scope discipline here is what keeps the whole vision trainable.

**⚠️ Resourcing note (new):** the SLM Track (T1–T5) is a separate program from the fact-layer
phases (P6–P8) — it needs licensing diligence (base model + training corpus), contamination
controls, and training infra that CLI/MCP work doesn't. Do not let it compete for the same cycles
as P6–P8 until T2-lite (item 1 above) passes. If it never gets funded or never passes its gate,
the fact layer is still the product — see Kill-switches at the bottom.

---

## Gap map: vision requirement → phase

```
 VISION REQUIREMENT           P0–P5 STATUS      NEW PHASE
 ─────────────────────────────────────────────────────────────
 "feature / endpoint / X"     symbols only   →  P6 feature layer
 brownfield understanding     none           →  P6 temporal/git
 "how WELL implemented"       complexity     →  P7 quality signals
 verdicts, not just facts     none           →  P7 rubric engine
 "performant"                 none           →  P8 runtime ingestion
 "anything" (DB/config/API)   source only    →  P8 cross-boundary
 the 3–9B SLM itself          none           →  SLM Track (parallel)
 "search by behavior/intent"  none           →  not scheduled — see note
```

**L5 note (new):** the product's original 5-layer mental model (`docs/philosophy.md`) has a fifth
layer — Intent Analysis / semantic search via embeddings (`docs/l5-semantic-logic.md`) — that does
not correspond to either roadmap's Phase 5 (which is data-flow analysis) and has no slot in P6–P9
either. It is **not currently scheduled**. If it's still wanted, the natural home is inside P6
(feature layer) as a demand-driven addition, not a numbered phase of its own — see
`philosophy.md` for the full L-level ↔ P-phase mapping and `l5-semantic-logic.md` for the
annotation marking it unscheduled.

---

## Phase 6 — Feature layer + temporal layer (the brownfield unlock)

*Two small, high-leverage additions that pivot KnowCode from "symbol graph" to "feature graph with history." No new heavy analysis machinery — both ride the Phase 1 index. **Per the execution order above, this runs in parallel with P3, immediately after M1/M2 — not after P5.***

### 6.1 Entrypoint & feature slicing

The pivot from symbols to the vocabulary humans and agents actually use ("the checkout endpoint," "the export job").

- **Framework-aware entrypoint extraction** via Tree-sitter queries: HTTP routes (FastAPI/Flask decorators, Express/Hono handlers, Spring annotations, Go mux registrations), CLI commands, event/queue handlers, cron/scheduled jobs, test entrypoints.
- **Feature slice** = reachability closure from an entrypoint over the (dispatch-resolved, per P4) call graph:

```
 knowcode feature list                      # discovered entrypoints
 knowcode feature slice POST:/checkout      # symbols constituting it
 knowcode feature slice POST:/checkout --stats
   → symbols: 34   files: 9   untyped: 6   tests touching: 3
```

- Schema addition: `entrypoints(id, kind, route/name, symbol_id, framework)` — already provisioned in `technical-roadmap.md` §1.1.

**⚠️ CRITICAL:** entrypoint extraction is per-framework query work — a long tail. Ship 3–4 frameworks that cover the demo/design-partner repos; publish the query format so frameworks are community-addable. Do not attempt exhaustive coverage before validating the feature-slice concept itself.

### 6.2 Temporal / git layer

Brownfield understanding is history. All deterministic, all sitting in `.git`:

- **Churn per symbol/file** (change frequency over configurable windows)
- **Hotspots** = complexity (P3) × churn — the validated Tornhill "crime scene" method; implement the literature, don't invent
- **Co-change coupling**: files/symbols that change together across commits without a static edge between them → hidden dependency detection (a signal *no static-only tool has*)
- **Symbol age + author dispersion** (knowledge-concentration risk)

```
 knowcode hotspots [--top N]
 knowcode coupling <path>        # co-change partners, support/confidence
 knowcode history <fqn>          # churn timeline for one symbol
```

- Schema addition: `revisions(file_id, commit_sha, ts, author_hash)` — already provisioned in `technical-roadmap.md` §1.1 — + derived stats tables. **Note:** hash author identities by default — this data can be read as employee surveillance; make author-level views opt-in and say so in docs.

**Exit criteria:** hotspot ranking on a real brownfield repo matches intuition of someone who knows it; co-change detection surfaces ≥1 non-obvious coupling in a test corpus.

---

## Phase 7 — Quality signals + rubric engine ("how well")

*Per the execution order above, this needs P3 (CFG) for error-path completeness, so it lands after P3/P4 land for real — later than P6, earlier than the SLM track.*

### 7.1 Deterministic quality signals

Each signal is a fact with provenance, joined to symbols/features:

| Signal | Method | Depends on |
|---|---|---|
| Test linkage | test-file → symbol via import + call edges | P1 |
| Coverage ground truth | ingest coverage.xml / lcov / go-cover | parser only |
| Error-path completeness | CFG paths that raise/return-err with no handler in slice | P3 |
| Contract coverage | typed vs untyped params/returns per feature | P1 |
| Doc presence | docstring/comment-block detection per public symbol | P1 |
| Convention conformance | repo-local idiom mining (how does THIS repo do auth/logging/validation) + deviation flags | P1 + P6 |

**⚠️ CRITICAL:** convention conformance is the brownfield differentiator (nobody ships "this deviates from how your codebase does it") but is the hardest to make deterministic. v1 = explicit, repo-configured patterns (`conventions.toml`: "handlers must call `require_auth`"), checked mechanically. *Mined/learned* conventions are an SLM-track task later — do not let statistical pattern mining creep into the fact layer and dilute the determinism claim.

### 7.2 Rubric engine (facts → verdicts)

The deterministic *verdict function* — this is what makes "how well implemented" answerable without an LLM in the loop:

```
 rubric "endpoint-quality" v1.2 =
   f( test_linkage      weight 3
    , error_path_cov    weight 3
    , typed_surface     weight 2
    , hotspot_risk      weight 2      ← P6 temporal
    , doc_presence      weight 1 )
   → grade A–F + per-factor breakdown + every input fact cited
```

- Rubrics are **versioned, explainable, per-repo overridable** (TOML/YAML in `~/.knowcode/` or repo-local).
- `knowcode assess <feature|symbol|path> [--rubric X]` → verdict + cited facts.
- **Governance-layer join:** rubric verdicts as preflight gates ("agent may not merge a change that drops endpoint grade below B") — this is the suite's governance story made executable.

**⚠️ CRITICAL:** rubric weights are opinions wearing a deterministic costume. The defensible claim is *reproducibility and transparency* ("same inputs → same grade, every factor shown"), never objectivity. State this in docs preemptively — it's the first attack a skeptical reviewer will make.

**Exit criteria:** `assess` produces a stable, explained grade on 3 repos; changing one input fact changes the grade predictably; a rubric edit is diffable and versioned.

---

## Phase 8 — Runtime ingestion + cross-boundary graph

### 8.1 Runtime ingestion ("performant", honestly)

**⚠️ CRITICAL — the biggest conceptual boundary in the vision:** performance is not statically decidable. KnowCode stays deterministic by *ingesting measured facts*, never predicting:

```
 SOURCES (ingest, join to symbols)        STATIC SIDE (suspicion flags)
 ────────────────────────────────         ────────────────────────────
 OTel spans (span name → symbol)          N+1 query shapes
 pytest-benchmark / criterion / JMH       sync-IO-inside-async
 profiler output (py-spy, pprof)          nested loops over collections
 k6 / load-test summaries                 unbounded reads into memory
```

- Schema: `measurements(symbol_id, metric, value, unit, source, captured_at, env_hash)` — already provisioned in `technical-roadmap.md` §1.1.
- Vocabulary discipline: static detectors emit **"perf-suspect"**; only ingested measurements earn **"measured"**. The rubric engine may use both but must label which is which.
- Sequencing: build after a design partner brings real traces — speculative ingestion formats are wasted work.

### 8.2 Cross-boundary graph (scoped)

Features touch non-code artifacts. Incremental, demand-driven:

1. **Config keys** — env-var/config-file key extraction + usage sites (small, high value)
2. **SQL surface** — string/query extraction, table-name linkage to migrations
3. **API contracts** — OpenAPI/proto spec ↔ handler drift detection
4. ⛔ **Not**: full polyglot IR, IaC graphing, schema semantics — each is a product unto itself

---

## SLM Track — the 3–9B workstation analyst

*A parallel **program**, not a phase — see Resourcing note above. Its funding decision is gated on
T2-lite (execution order item 1). Its feasibility rests on one structural advantage:*

```
 THE SELF-GROUNDING FLYWHEEL
 ────────────────────────────────────────────────────────────
              ┌────────────────────────────────┐
              │  KnowCode index (facts P1–P8)   │
              └────────┬───────────────┬───────┘
       generates       │               │  verifies
                       ▼               ▼
        (question, tool-context,   EVAL HARNESS: the index IS
         grounded answer) triples  the answer key. "Who calls
        at scale, from ANY         X?" has ONE correct answer,
        indexed OSS repo           checked mechanically, free.
                       │               ▲
                       ▼               │
              post-train 3–9B ─────────┘
              (tool-use over KnowCode MCP +
               fact-cited assessment style)
```

**Why this is an unfair advantage:** verifiable rewards are precisely what makes small-model RL/DPO work. Most teams hand-label or LLM-judge their training data; the deterministic index generates *and* grades unlimited training signal from any indexed repository. This is also continuous with prior internal SLM-cost-reduction work — same thesis, bigger substrate. *(Specifics withheld from this public doc; not load-bearing for the roadmap itself.)*

### T1 — Task taxonomy (define before any data generation)

The SLM **calls the index; it does not memorize codebases**:

```
 TASK CLASS              EXAMPLE                          VERIFIED BY
 ──────────────────────────────────────────────────────────────────────
 tool-use navigation     "find all callers of X,          exact match vs
                          then their tests"                index query
 multi-hop synthesis     "is the checkout slice           derivable from
                          fully error-handled?"            P6+P7 facts
 assessment w/ citation  "grade this endpoint,            every cited fact
                          justify each factor"             checkable
 diff impact             "what does this patch            P1 impact vs
                          risk breaking?"                   ground truth
 explanation             "why is this a hotspot?"         facts correct +
                                                          style-judged
```

⛔ **Out of scope for the SLM:** code generation, autonomous editing, repo-wide refactoring. It is the *analyst*, not the *author* — that keeps 3–9B sufficient and keeps the lane clear of frontier coding models.

### T2 — Eval harness (BUILD FIRST — and build a lite version even earlier, see execution order item 1)

**⚠️ CRITICAL — cheapest kill-switch in the whole program:** before training anything, run frontier models with KnowCode MCP tools against the harness. If a frontier model with perfect tools can't produce reliably grounded assessments, a 9B model won't either — and that lesson costs an eval suite, not a training run. The harness also becomes the regression suite for every later checkpoint.

- Metrics: tool-call correctness, fact-citation accuracy (every cited fact exists and is true in the index), assessment stability across runs, tokens-per-correct-answer (the thesis metric).
- **T2-lite (new):** a small hand-built version of this harness, run against M1/M2's tool surface alone (refs/impact/hierarchy, no P6-P8 facts yet). Full T2 with P7-derived assessment tasks comes later; T2-lite exists to fail fast and cheap.

### T3 — Synthetic data generation

- Generators walk indexed OSS repos and emit triples per T1 task class; difficulty scales with graph distance (1-hop → multi-hop → cross-feature).
- **⚠️ Contamination note:** benchmark repos must be excluded from generation; log repo provenance per triple.
- **⚠️ License note:** training-data generation from OSS repos inherits their licenses — restrict the corpus to permissive licenses and record an AI-BOM-style provenance manifest. (This is the Homestead thesis applied to KnowCode's own supply chain — dogfooding that becomes a talking point.)

### T4 — Post-training

- Ladder: SFT on tool-trajectories → DPO/RL with mechanically-verified rewards → distill assessment style from frontier teacher *constrained to cited facts*.
- Candidate bases (verify current landscape at execution time): Qwen-coder-class, Llama-class, Phi-class in the 3–9B band. **⚠️ License gate:** base-model license must permit local redistribution/deployment — a Llama-licensed base complicates the "private workstation OS" story; check before committing training compute.

### T5 — Serving = the suite closing its own loop

```
 Homestead        → serves + inventories the SLM (audit trail incl.)
 KnowCode         → grounds it (MCP fact tools)
 [governance layer] → governs it (rubric gates, action lineage)
```

The SLM is the suite's first *native inhabitant* — the strongest possible demo of the "local-first AI governance" narrative: a private model, served locally, grounded deterministically, governed auditably.

---

## Honest boundaries (state these publicly, before critics do)

1. **"How well implemented" is partly irreducible judgment.** The claim: *every assessment decomposes into cited, checkable facts*. Auditability is the differentiator, not fact-free correctness.
2. **Performance verdicts without measurements are suspicions.** The measured/suspect vocabulary split is non-negotiable.
3. **Rubrics are transparent opinions**, reproducible and versioned — not objectivity.
4. **The SLM will be wrong sometimes.** The design goal is *cheaply-checkable* wrongness: every claim links to index queries anyone can re-run.
5. **Dynamic languages cap precision** (per P4). Confidence tags flow through features, rubrics, and SLM citations — the honesty mechanism is end-to-end or it is nothing.

---

## Kill-switches & pivots

| Signal | Read | Pivot |
|---|---|---|
| T2-lite/T2 harness: frontier models + tools still ungrounded | judgment layer premise fails | fact layer remains the product; sell P6–P8 without an SLM; **do not fund T3/T4** |
| Feature slicing doesn't match human intuition on real repos | wrong abstraction | stay at symbol/file granularity; revisit entrypoint model |
| Rubric verdicts rejected by design partners as arbitrary | verdict function premature | ship signals raw, let partners weight them; harvest their weights as v2 rubrics |
| 3–9B can't hold multi-hop tool use | size band wrong | 14B-class local, or SLM-as-router to frontier — grounding layer survives either way |
| A funded player ships deterministic-grounding-as-a-product | category validated, race on | lean into local-first + suite integration + SLM flywheel as differentiation |

The load-bearing property of this plan: **every kill-switch leaves the fact layer standing.** The SLM is the vision's ceiling; the deterministic index is its floor, and the floor is valuable alone.
