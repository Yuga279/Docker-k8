# More Agentic AI Concepts: Workflows, Reliability & Safety

Ten standalone Python scripts covering the concepts you need **once the basic agent loop works**: how to structure multi-step LLM workflows, how to plan efficiently and re-plan when things change, how to manage memory and context, and how to make agents **reliable and safe** (checkpoints, error contracts, sandboxing).

Like the other folders, every script is dependency-free and uses mock data in place of LLM calls. This README explains **what each concept is, how the script shows it, where it's used in real systems, and what to watch out for**.

> New to agents? Read [`../agentic_ai_patterns/`](../agentic_ai_patterns/) first (ReAct, tool use, plan-and-execute, HITL). This folder builds on those patterns.

---

## Contents

- [Workflows vs agents](#workflows-vs-agents)
- [Quick reference](#quick-reference)
- **Workflow patterns**
  1. [Prompt chaining](#1-prompt-chaining--01_prompt_chainingpy)
  2. [Parallelisation: sectioning & voting](#2-parallelisation-sectioning--voting--02_parallelization_votingpy)
  3. [Evaluator-optimizer loop](#3-evaluator-optimizer-loop--03_evaluator_optimizer_looppy)
- **Planning**
  4. [ReWOO (Reasoning Without Observation)](#4-rewoo-reasoning-without-observation--04_rewoo_patternpy)
  5. [Adaptive re-planning](#5-adaptive-re-planning--05_adaptive_replanningpy)
- **Memory & context**
  6. [Procedural memory](#6-procedural-memory--06_procedural_memorypy)
  7. [Context isolation & compression](#7-context-isolation--compression--07_context_isolation_compressionpy)
- **Reliability & safety**
  8. [Checkpointing & replay](#8-checkpointing--replay--08_checkpointing_replaypy)
  9. [Error-aware tool contracts](#9-error-aware-tool-contracts--09_error_aware_tool_contractspy)
  10. [Tool sandboxing & dry runs](#10-tool-sandboxing--dry-runs--10_tool_sandboxing_dry_runpy)
- [How these fit into a production agent](#how-these-fit-into-a-production-agent)
- [How to run](#how-to-run)

---

## Workflows vs agents

A useful distinction (popularised by Anthropic's *Building Effective Agents* guidance) separates two kinds of LLM system:

| | **Workflow** | **Agent** |
|-|--------------|-----------|
| Who decides the steps? | **You**, in code | **The LLM**, at runtime |
| Predictability | High: same path every time | Lower: the path varies with the situation |
| Cost / latency | Lower, bounded | Higher, variable |
| Best for | Well-understood, repeatable tasks | Open-ended tasks where the steps can't be known in advance |

Concepts **1–3** are **workflow** patterns: chaining, parallelisation and evaluator-optimizer. Together with routing and orchestrator-workers (see `agentic_ai_patterns/05` and `/07`) they form the standard set of workflow building blocks. Concepts **4–5** sit between workflows and agents (structured planning). Concepts **6–10** apply to both and are about making them **work well and fail safely**.

**Start with a workflow and move to an agent only when you need the flexibility.**

---

## Quick reference

| # | Concept | Problem it solves | Script |
|---|---------|-------------------|--------|
| 1 | Prompt chaining | One giant prompt does too much and does it badly | `01_prompt_chaining.py` |
| 2 | Parallelisation & voting | Independent checks run slowly in sequence; single answers are unreliable | `02_parallelization_voting.py` |
| 3 | Evaluator-optimizer | First drafts miss requirements | `03_evaluator_optimizer_loop.py` |
| 4 | ReWOO | ReAct calls the LLM before every tool call, which is slow and costly | `04_rewoo_pattern.py` |
| 5 | Adaptive re-planning | Static plans break when reality differs | `05_adaptive_replanning.py` |
| 6 | Procedural memory | The agent repeats mistakes and forgets team conventions | `06_procedural_memory.py` |
| 7 | Context isolation & compression | Sub-agents drown in irrelevant history | `07_context_isolation_compression.py` |
| 8 | Checkpointing & replay | A failure at step 9 of 10 means starting over | `08_checkpointing_replay.py` |
| 9 | Error-aware tool contracts | Agents can't tell *why* a tool failed, so they can't recover | `09_error_aware_tool_contracts.py` |
| 10 | Sandboxing & dry runs | Agents change real systems with no preview or permission check | `10_tool_sandboxing_dry_run.py` |

---

# Workflow patterns

## 1. Prompt chaining — `01_prompt_chaining.py`

### What it is
Break a task into a **fixed sequence of LLM calls**, where each stage does **one job** and passes **structured output** to the next:

```
 raw incident text
      │
      ▼  Stage 1: EXTRACT     → {service, symptom}
      ▼  Stage 2: ANALYSE     → + {hypothesis, mitigation}
      ▼  Stage 3: FORMAT      → "[checkout-api] Issue: … Likely cause: … Next step: …"
```

Each stage has a **small, focused prompt**, which is easier to write, test and debug than one prompt that extracts, reasons and formats at once. You trade a little latency (more calls) for higher accuracy and control.

### How the script implements it
- `stage1_extract_points()` turns the raw incident text into a dict (service, symptom, raw text).
- `stage2_root_cause_hypothesis()` adds a hypothesis and mitigation, merging with `extracted | {…}` so **earlier fields are carried forward**.
- `stage3_format_status_update()` renders a human-readable status line.

The stage outputs are hard-coded here. In a real system each stage is an LLM call whose output is validated before the next stage runs.

### Use cases
- **Incident management**: extract → diagnose → draft a status-page update.
- **Document processing**: extract fields from a contract → check against policy → generate a summary.
- **Content**: outline → draft → translate → format for publication.
- **Code**: write the spec → generate code → generate tests.

### Best practices
- Add **gates** between stages: validate each stage's output (schema, required fields, sanity checks) and stop early if it fails, rather than passing garbage down the chain.
- Use **structured output** (JSON) between stages, not free text.
- Use a cheaper or faster model for simple stages (extraction, formatting) and a stronger one for reasoning stages.

---

## 2. Parallelisation: sectioning & voting — `02_parallelization_voting.py`

### What it is
Run several LLM calls **at the same time**, in one of two flavours:

| Flavour | What runs in parallel | How results combine | Why |
|---------|----------------------|---------------------|-----|
| **Sectioning** | *Different* sub-tasks | Merge them all | Speed; focus on one aspect per call |
| **Voting** | The *same* task several times (or with different prompts or models) | Majority or consensus | Reliability and confidence |

```
 Sectioning:                         Voting:
   ┌─► check_latency    ─┐             ┌─► classifier #1 → billing      ─┐
 ──┤                     ├─► merge   ──┼─► classifier #2 → billing      ─┼─► majority: billing (0.67)
   └─► check_error_rate ─┘             └─► classifier #3 → tech_support ─┘
```

### How the script implements it
- **Sectioning**: `run_sectioned_checks()` submits `check_latency` and `check_error_rate` to a `ThreadPoolExecutor` so they run **concurrently**, then merges them into one dict. In real code these would be I/O-bound LLM or API calls, which is where threads or `asyncio` give large speed-ups.
- **Voting**: `vote_on_classification()` counts votes with `Counter`, picks the most common label, and reports **confidence = winner's votes ÷ total votes** (2 of 3 = 0.67).

### Use cases
- **Sectioning**
  - Health checks across many services at once.
  - Guardrails running alongside the main response (one call answers while another screens for policy violations).
  - Reviewing a document for security, style and legal issues in parallel, each with a specialised prompt.
- **Voting**
  - Content-moderation decisions where a false negative is costly.
  - Ticket classification: use the confidence score to send low-agreement cases to a human.
  - Code review: flag a vulnerability only if several independent reviews agree.

### Trade-offs
- ✅ Sectioning cuts latency; voting improves reliability and **produces a usable confidence score**.
- ❌ Voting multiplies cost by the number of voters.
- ❌ Voters that share the same model and prompt share the same blind spots. Vary the prompts, temperature or models for real diversity.

---

## 3. Evaluator-optimizer loop — `03_evaluator_optimizer_loop.py`

### What it is
Two roles in a loop:
- The **optimizer** (generator) produces a candidate.
- The **evaluator** checks it against **explicit criteria** and returns **pass/fail plus specific feedback**.

The loop continues until the evaluator passes the candidate or `max_rounds` is reached.

```
 ┌─► optimizer(feedback) ──► candidate ──► evaluator ──► pass? ──yes──► return
 │                                              │
 └──────────── feedback: "Specify backoff and a max retry cap" ◄── no
```

This is Reflection (`agentic_ai_patterns/03`) with the critic split into a **separate, independent evaluator**, which makes it easier to swap in deterministic checks (tests, linters, schema validators) or a different model.

### How the script implements it
- `optimize(attempt, feedback)`: attempt 1 returns a vague *"Retry failed requests."*, later attempts return the improved version.
- `evaluate(candidate)` requires both **"backoff"** and a **cap** ("max" or "cap"), and returns feedback describing what's missing.
- `run_evaluator_optimizer(max_rounds=3)` loops and reports `passed`, `rounds` and `final_output`. If it never passes, it also returns `last_feedback`.

Output: **passes in round 2**.

### What to notice
`optimize()` receives `feedback` but **doesn't use it**: it improves on attempt 2 because that's hard-coded. In a real system, **feeding the evaluator's feedback into the next generation prompt is the whole point**. It's what makes round 2 better than round 1 rather than just a random retry.

### Use cases
- **Code generation**: generate → run tests → feed failures back → regenerate.
- **Translation and writing**: check against a glossary, tone or length requirements.
- **Search and research**: is the answer complete? If not, what's missing? Search again.
- **SQL generation**: generate → `EXPLAIN` / dry-run → fix errors.

### When it works well
Use this when (a) you can state **clear evaluation criteria**, and (b) **feedback demonstrably improves** the next attempt. If you can't say what "good" looks like, the evaluator can't help.

---

# Planning

## 4. ReWOO (Reasoning Without Observation) — `04_rewoo_pattern.py`

### What it is
From *ReWOO: Decoupling Reasoning from Observations for Efficient Augmented Language Models* (Xu et al., 2023). Instead of ReAct's *think → act → observe → think → act…*, ReWOO uses three modules:

```
 1. PLANNER  (1 LLM call)   writes the full plan with placeholders:
        #E1 = lookup_pricing[plan]
        #E2 = lookup_sso[plan]              (a step may reference earlier evidence, e.g. tool[#E1])

 2. WORKER   (no LLM)       executes each tool call and fills the placeholders:
        #E1 → "$49/month per workspace"
        #E2 → "SAML SSO is included on the Business plan."

 3. SOLVER   (1 LLM call)   answers using the plan plus all evidence
```

Because the planner doesn't wait for each observation, it is **much cheaper in tokens** than ReAct: the LLM is called about twice in total instead of once per tool call, and the long history isn't re-sent each time.

### How the script implements it
- `plan`: two steps with IDs `#E1` and `#E2` (hard-coded; produced by the planner LLM in practice).
- `call_tool()` is the **worker**, mapping each tool name to mock data.
- `evidence` is a dict `{"#E1": …, "#E2": …}`, and the **solver** substitutes the values into the final answer.

### Use cases
- **Predictable multi-lookup questions**: "What's the price and is SSO included?", "Compare these three products' specs".
- **High-volume pipelines** where token cost per request matters.
- **Parallel tool execution**: independent `#E` steps can run concurrently.

### Trade-offs vs ReAct
| | ReWOO | ReAct |
|-|-------|-------|
| LLM calls | ~2 per task | 1 per step |
| Adapts to surprising results | ❌ The plan is fixed before seeing any evidence | ✅ |
| Parallel tool calls | ✅ Easy | Harder |

When a tool returns something unexpected (an error, missing data), ReWOO can't adapt mid-plan. Combine it with **re-planning** (5) or fall back to ReAct.

---

## 5. Adaptive re-planning — `05_adaptive_replanning.py`

### What it is
Start with a plan, but **revise the remaining steps** when an observation reveals something the original plan didn't anticipate. This fixes the main weakness of Plan-and-Execute and ReWOO.

```
 initial plan:   [check_service_health, close_ticket]
                        │
                        ▼ observation: "Degraded: disk usage at 94%"   ← unexpected!
 re-planned:     [prune_old_logs, recheck_service_health, close_ticket]
                        │
                        ▼
 result:   pruned 18 GB → healthy at 58% → ticket closed
```

### How the script implements it
- `remaining_steps` is a queue processed with `pop(0)`.
- After `check_service_health` observes 94% disk usage, the remaining plan is **replaced** with a remediation sequence (prune logs → re-check → close).
- The `replanned` flag ensures re-planning happens **once**, a simple guard against infinite re-planning.
- Without re-planning, the agent would have **closed the ticket on a degraded service**.

### Use cases
- **Incident remediation and SRE runbooks**: the diagnosis changes the fix.
- **Travel and booking agents**: the flight is sold out, so re-plan with alternatives.
- **Data pipelines**: a schema changed, so insert a migration step.
- **Coding agents**: a test failure reveals a missing dependency, so add an install step.

### Design guidance
- Re-plan on **specific triggers** (errors, thresholds, unexpected values), not after every step, to limit cost.
- **Bound** re-planning (max re-plans or a total step budget) to avoid oscillating.
- **Verify** after remediation (`recheck_service_health`). Never assume a fix worked.
- Record *why* the plan changed in the trace, for debugging and audit.

---

# Memory & context

## 6. Procedural memory — `06_procedural_memory.py`

### What it is
Memory of **how to do things**: rules, playbooks and conventions learned from experience or set by the team, applied automatically when a matching task comes up. It complements:
- **semantic memory**: facts ("the user prefers TypeScript");
- **episodic memory**: past events ("last Tuesday's deploy failed").

```
 rules:   when "sql" → "Always include a LIMIT clause and avoid SELECT * in production queries."
          when "api" → "Include idempotency key guidance for write endpoints."

 task: "Write a SQL query to inspect recent orders"  → matches "sql" → rule injected into context
```

### How the script implements it
- `ProceduralMemoryStore.add_rule(trigger_keyword, instruction)` stores rules.
- `get_applicable_rules(task)` returns every rule whose trigger appears in the task text.
- `run_with_procedures()` prefixes the output with the applied rules, or "Standard formatting" if none match.

### Use cases
- **Coding agents**: project conventions ("use our logger, not print", "all migrations must be reversible"). Rule files such as `CLAUDE.md`, `AGENTS.md` and editor rule files are procedural memory written by humans.
- **Support agents**: "for refund requests over $500, always collect the order ID and escalate".
- **Self-improving agents**: after a mistake is corrected, store a rule so it isn't repeated.

### Production considerations
- Matching by substring is fragile: `"sql"` also matches "postgre**sql**" and "my**sql**" (fine here, but not always), and `"api"` matches "r**api**d". Use **semantic matching** (embeddings) or tags.
- Rules accumulate. Version them, review them, and remove ones that conflict or go stale.
- Inject **only the matching rules**, not all of them, to save context and avoid confusing the model (see concept 7 and [`../agentic_design_system/03_layered_scoped_context.py`](../agentic_design_system/03_layered_scoped_context.py)).

---

## 7. Context isolation & compression — `07_context_isolation_compression.py`

### What it is
Two techniques for **context engineering**, deciding exactly what goes into each LLM call:

- **Isolation**: a sub-agent gets **only what it needs for its task**, not the whole conversation. Irrelevant context costs tokens, distracts the model, and can leak information between tasks.
- **Compression**: long histories are **reduced to the key facts** (summaries, bullet points) before being passed on.

```
 full session history                       sub-agent "capacity_check" receives
 ─────────────────────                       ──────────────────────────────────
 "User asked about lunch spots nearby."   ✗
 "Chatted about weekend movies."          ✗
 "Target DB is PostgreSQL 16 on AWS RDS." ✓  ─►  2 facts, nothing else
 "Read replicas are enabled in ap-south-1." ✓
```

### How the script implements it
- `compress_notes(verbose_notes, max_items=2)` keeps the **last** `max_items` notes.
- `sub_agent_task()` receives only the topic and those compressed facts.

### What to notice
Keeping the **most recent** items works here only because the relevant facts happen to be last. If the user had mentioned lunch again at the end, the database facts would be dropped. Real compression selects by **relevance**, not recency:
- filter notes by similarity to the sub-agent's task (embeddings);
- or ask an LLM to "extract only facts relevant to *capacity planning*";
- or keep structured state (a `facts` dict) instead of raw history.

### Use cases
- **Multi-agent systems**: the supervisor sends each worker a minimal, task-specific brief.
- **Long conversations**: summarise older turns to stay within the context window.
- **Privacy**: a sub-agent that calls an external API should not receive the user's unrelated personal details.
- **Cost control**: fewer input tokens per call.

---

# Reliability & safety

## 8. Checkpointing & replay — `08_checkpointing_replay.py`

### What it is
Save a **snapshot of the workflow state after each completed step**, so a failed or interrupted run can **resume from the last checkpoint** instead of starting over.

```
 Run 1:  fetch_records ✓ [checkpoint 1] → transform_records ✗ FAIL
 Run 2:  (load checkpoint 1) → transform_records ✓ [cp 2] → publish_report ✓ [cp 3]
         fetch_records is NOT repeated
```

### How the script implements it
- `CheckpointRunner.checkpoints` stores `{step_index, step, state}` after every successful step (a copy of the state, so later changes don't alter saved snapshots).
- `run(fail_at_step=2)` simulates a crash at step 2, leaving 1 saved checkpoint.
- `run(resume=True)` restores the last checkpoint's state and continues from the next step. The final `step_count` is 3, which proves no step ran twice.

### Use cases
- **Long-running agents** (minutes to hours): research, data migration, large code changes.
- **Human-in-the-loop pauses**: save state while waiting for approval, then resume the next day ([`../agentic_ai_patterns/08_human_in_the_loop.py`](../agentic_ai_patterns/08_human_in_the_loop.py)).
- **Expensive steps**: don't re-run a costly LLM call or API batch after an unrelated failure.
- **Debugging ("time travel")**: replay from any checkpoint with a modified state to reproduce or explore a failure.

### Production considerations
- Persist checkpoints in **durable storage** (database, Redis, object store), not memory.
- Resume from the checkpoint's own `step_index + 1`. The demo uses `len(self.checkpoints)`, which only works for a single run.
- Make steps **idempotent** (safe to run twice), because a crash can happen *after* a side effect but *before* the checkpoint is saved.
- Tools: LangGraph checkpointers, Temporal, AWS Step Functions, Azure Durable Functions.

---

## 9. Error-aware tool contracts — `09_error_aware_tool_contracts.py`

### What it is
Tools return **structured results that describe failure precisely**, rather than raising exceptions or returning vague strings, so the agent (or orchestration code) can **decide how to recover**:

```
 { "ok": false,
   "error_code": "INDEX_STALE",      ← machine-readable: what went wrong
   "retryable": false,               ← should we try again?
   "message": "Primary index lags behind real-time events." }   ← human/LLM-readable
```

| Error type | `retryable` | Right response |
|------------|-------------|----------------|
| Timeout, rate limit (429), 503 | `true` | Retry with backoff |
| Stale data, wrong tool for the job | `false` | **Fall back** to an alternative tool |
| Invalid arguments | `false` | Fix the arguments and call again (the LLM can do this if the message is clear) |
| Permission denied | `false` | Stop, or escalate to a human |

### How the script implements it
- `primary_search_tool()` returns `INDEX_STALE` for "realtime" queries and normal results otherwise.
- `smart_retrieve()` reads the `error_code` and **routes to `fallback_stream_tool()`** for `INDEX_STALE`, recording the `reason` in the result.
- Standard query → `source: primary`; realtime query → `source: fallback_stream, reason: INDEX_STALE`.

### Use cases
- **Agents calling external APIs** that fail in many different ways.
- **Multi-source retrieval** with fallbacks (cache → primary DB → live API).
- **Self-correcting agents**: a clear error message such as *"date must be YYYY-MM-DD, got '12/11'"* lets the LLM fix its own call.

### Production considerations
- The `retryable` flag is returned but not used in this demo. A complete handler would **retry retryable errors** (with exponential backoff and a cap) before falling back.
- Define a **shared error schema** across all tools so the agent handles them uniformly.
- Never put secrets or stack traces in `message`: it goes into the LLM context and possibly to the user.

---

## 10. Tool sandboxing & dry runs — `10_tool_sandboxing_dry_run.py`

### What it is
Two safety mechanisms for tools that **change things**:

1. **Dry run**: simulate the action and return a **preview** of what *would* happen, without changing anything. Dry run is the **default**.
2. **Permission scopes**: each action requires a scope (`read`, `write`…), and the call is **blocked** unless the agent's credentials grant it (least privilege).

```
 scale_replicas(worker-pool)
   dry_run=True                       → "Would execute … (requires 'write')"   mutated: false
   dry_run=False, scopes={read}       → BLOCKED: missing 'write'               mutated: false
   dry_run=False, scopes={read,write} → executed                                mutated: true
```

### How the script implements it
- `run_action(action, target, dry_run=True, allowed_scopes=None)`:
  - `dry_run` **defaults to `True`**, so a live change requires an explicit opt-in. This is a safe default.
  - `allowed_scopes` defaults to `{"read"}`: least privilege.
  - Mutating actions (`scale_replicas`, `update_config`) require `write`.
- Every result reports `mutated: true/false`, so callers and logs always know whether anything changed.

### Use cases
- **Infrastructure agents**: preview `terraform plan`-style changes before applying them.
- **Database agents**: show affected row counts before an `UPDATE` / `DELETE`.
- **Email and messaging agents**: show the draft and recipient list before sending.
- **Approval flows**: the dry-run preview is exactly what a human reviews in an approval gate.

### Production considerations
- A dry run should also report whether the live call **would be blocked** (the demo's preview mentions the required scope but doesn't check it).
- Enforce scopes in the **tool/API layer with real credentials**, not in agent logic the model could talk its way around.
- **Sandbox code execution** (containers, microVMs, restricted file and network access) for agents that run code they generated.
- Combine with HITL: dry run → human approves the preview → live run with a short-lived write credential.

---

## How these fit into a production agent

```
 request
   │
   ▼
 router / prompt chain (1) ───────────────────────────────┐
   │                                                       │
   ▼                                                       │
 planner: ReWOO plan (4) ─► workers in parallel (2)        │  context isolation &
   │          │                                            │  compression (7) for
   │          └─► tools with error contracts (9)           │  every sub-call
   │                 └─► mutating tools: dry run + scopes (10) ─► HITL approval
   │                                                       │
   ▼                                                       │
 unexpected observation? ─► re-plan (5)                    │
   │                                                       │
   ▼                                                       │
 evaluator-optimizer on the final output (3) ◄─────────────┘
   │
   ▼
 answer

 Throughout: procedural memory (6) injects matching rules;
             checkpoints (8) after every step make the whole run resumable.
```

---

## How to run

**Requirements:** Python **3.10+** (the scripts use `X | None` and `set[str]` type hints). No third-party packages.

From the repository root:

```bash
python more_agentic_concepts/01_prompt_chaining.py
python more_agentic_concepts/02_parallelization_voting.py
# ...and so on for 03–10
```

Each script prints its intermediate state and result. Try changing the inputs, for example `fail_at_step=3` in the checkpointing demo, adding a third voter, or giving the sandbox different scopes, to see each mechanism respond.

### Related folders
- [`../agentic_ai_patterns/`](../agentic_ai_patterns/): core agent patterns (ReAct, plan-and-execute, reflection, tool use, router, supervisor, HITL, guardrails).
- [`../agentic_design_system/`](../agentic_design_system/): design systems that agents can use safely, and UI patterns for agents.
- [`../ai_rag_concepts/`](../ai_rag_concepts/): retrieval, evaluation, guardrails, caching and memory for RAG.
