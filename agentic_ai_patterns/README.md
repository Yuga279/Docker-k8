# Agentic AI Design Patterns

Eleven standalone Python scripts, each showing one **design pattern for building AI agents**: systems where a language model doesn't just answer once but **reasons, chooses actions, uses tools, checks its own work and keeps going until a goal is met**.

The scripts use mock data and rule-based stand-ins for the LLM, so they run with no API keys or packages and every step is visible. This README explains **what each pattern is, how the script implements it, real-world use cases, trade-offs, and production equivalents**.

---

## Contents

- [What makes an AI system "agentic"](#what-makes-an-ai-system-agentic)
- [Quick reference](#quick-reference)
- [How the patterns relate](#how-the-patterns-relate)
- **Reasoning & control loops**
  1. [ReAct](#1-react-reason--act--01_react_patternpy)
  2. [Plan-and-Execute](#2-plan-and-execute--02_plan_and_executepy)
  3. [Reflection & Revision](#3-reflection--revision--03_reflection_and_revisionpy)
  11. [Goal-Seeking Loop](#11-goal-seeking-loop--11_goal_seeking_loop_agentpy)
- **Capabilities**
  4. [Tool Use / Function Calling](#4-tool-use--function-calling--04_tool_use_function_callingpy)
  9. [Memory-Augmented Agent](#9-memory-augmented-agent--09_memory_augmented_agentpy)
- **Coordination**
  5. [Router / Triage](#5-router--triage--05_router_triage_patternpy)
  6. [Multi-Agent Collaboration](#6-multi-agent-collaboration--06_multi_agent_collaborationpy)
  7. [Supervisor-Worker](#7-supervisor-worker-hierarchical--07_supervisor_worker_patternpy)
- **Safety & control**
  8. [Human-in-the-Loop](#8-human-in-the-loop-hitl--08_human_in_the_looppy)
  10. [Guardrailed Agent](#10-guardrailed-agent--10_guardrailed_agentpy)
- [Choosing patterns](#choosing-patterns)
- [Moving from demo to production](#moving-from-demo-to-production)
- [How to run](#how-to-run)

---

## What makes an AI system "agentic"

A plain LLM call is **one input → one output**. An agent wraps the model in a **loop** with **tools**, **state** and **stopping rules**:

```
            ┌──────────────────────────────────────────────┐
 goal ───►  │  decide next step  ──►  act (call a tool)    │
            │        ▲                      │              │
            │        └──── observe result ◄─┘              │
            │  stop when: goal met │ budget spent │ blocked │
            └──────────────────────────────────────────────┘
                              │
                              ▼
                         final answer
```

Four properties distinguish an agent from a single prompt:

| Property | Meaning | Patterns that add it |
|----------|---------|----------------------|
| **Autonomy** | The model chooses the next action, not a fixed script | ReAct (1), Goal-Seeking (11) |
| **Tool use** | It can act on the world: search, calculate, call APIs | Tool Use (4) |
| **State / memory** | It remembers what happened before | Memory-Augmented (9) |
| **Self-correction** | It checks and improves its own output | Reflection (3) |

With autonomy comes risk, so the **safety and control** patterns (Human-in-the-Loop (8), Guardrails (10), budgets in (11)) are not optional extras: they are part of the design.

---

## Quick reference

| # | Pattern | Core idea | Reach for it when… | Script |
|---|---------|-----------|--------------------|--------|
| 1 | ReAct | Interleave *Thought → Action → Observation* | The next step depends on what you just learned | `01_react_pattern.py` |
| 2 | Plan-and-Execute | Plan all steps first, then run them | The task is long but predictable | `02_plan_and_execute.py` |
| 3 | Reflection | Draft → critique → revise | Quality matters more than speed | `03_reflection_and_revision.py` |
| 4 | Tool Use | Model emits structured calls; code executes them | The model needs real data or exact computation | `04_tool_use_function_calling.py` |
| 5 | Router / Triage | Classify, then hand off to a specialist | Requests fall into distinct categories | `05_router_triage_pattern.py` |
| 6 | Multi-Agent Collaboration | Specialists pass shared state along a pipeline | The task has distinct roles (plan / build / review) | `06_multi_agent_collaboration.py` |
| 7 | Supervisor-Worker | A manager delegates sub-tasks and merges results | The work splits into independent parts | `07_supervisor_worker_pattern.py` |
| 8 | Human-in-the-Loop | Pause risky actions for approval | Actions cost money or can't be undone | `08_human_in_the_loop.py` |
| 9 | Memory-Augmented | Session + long-term facts + past episodes | Users return, and preferences matter | `09_memory_augmented_agent.py` |
| 10 | Guardrailed Agent | Check input, tools and output | Always, in production | `10_guardrailed_agent.py` |
| 11 | Goal-Seeking Loop | Iterate toward a measurable target under a budget | Success is a metric you can check | `11_goal_seeking_loop_agent.py` |

---

## How the patterns relate

```
                      ┌──── single-agent control loops ────┐
                      │  ReAct (1)        step by step     │
                      │  Plan-and-Execute (2)  plan first  │
                      │  Goal-Seeking (11)  until metric   │
                      │  Reflection (3)   improve output   │
                      └─────────────────┬──────────────────┘
                                        │ use
                      ┌─────────────────┴──────────────────┐
                      │  Tool Use (4)      Memory (9)      │  ← capabilities
                      └─────────────────┬──────────────────┘
                                        │ scale out to
                      ┌─────────────────┴──────────────────┐
                      │  Router (5) → pick one specialist  │
                      │  Collaboration (6) → pipeline      │  ← multi-agent
                      │  Supervisor (7) → fan out & merge  │
                      └─────────────────┬──────────────────┘
                                        │ wrapped by
                      ┌─────────────────┴──────────────────┐
                      │  Guardrails (10)   HITL (8)        │  ← safety layer
                      └────────────────────────────────────┘
```

A real coding assistant, for example, combines most of them: a **router** decides the task type, a **plan-and-execute** loop breaks it down, each step runs **ReAct** with **tools**, a **reviewer agent** (collaboration) applies **reflection**, **memory** recalls project conventions, **guardrails** block dangerous commands, and **HITL** asks before pushing code.

---

# Reasoning & control loops

## 1. ReAct (Reason + Act) — `01_react_pattern.py`

### What it is
From *ReAct: Synergizing Reasoning and Acting in Language Models* (Yao et al., 2022). The model alternates between three kinds of output:

| Step | Who produces it | Example |
|------|-----------------|---------|
| **Thought** | LLM | "I need the release window first." |
| **Action** | LLM (as a tool call) | `kb_lookup("deployment_window")` |
| **Observation** | Your code (tool result) | "Releases run 02:00–04:00 UTC on Tuesdays." |

The loop repeats until the model decides it has enough to answer. The key insight is that **reasoning tells the agent what to look up, and what it looks up changes its reasoning**. Neither works as well alone: reasoning-only hallucinates facts, and acting-only wanders without direction.

### How the script implements it
- `KB` holds two facts (the release window and the rollback rule). `run_tool()` is the single tool, `kb_lookup`.
- `ReActAgent.solve()` loops up to `max_steps=4`. Each step records `thought`, `action` and `observation` in a trace, the standard way to debug agents.
- The decision logic (a stand-in for the LLM) is: *if I don't yet know the deployment window, look it up; else if I don't know the rollback rule, look it up; else stop.*

### What to notice: a classic agent bug
Run it and you'll see the **same lookup four times** and no rollback step. The "do I know this yet?" check searches the notes for the words `"deployment window"`, but the observation says *"Standard releases run…"*. The check never succeeds, so the agent repeats itself until it hits `max_steps`.

This is one of the most common real-world agent failures: **looping on the same action because the agent can't tell it already has the answer**. Two lessons:
- Track **which actions have been taken** (or which facts are known) explicitly, not by string-matching free text.
- **Always cap steps.** `max_steps` is the only thing that stopped this loop.

### Use cases
- **Question answering over tools**: "When do releases happen and when does auto-rollback trigger?"
- **Troubleshooting assistants**: check a status page, read logs, then decide what to inspect next.
- **Research agents**: search, read, refine the search, read again.
- **Coding agents**: read a file, run a test, read the error, edit, re-run.

### Trade-offs
- ✅ Flexible: adapts to whatever each observation reveals.
- ❌ One LLM call per step, so it is slow and expensive for long tasks (Plan-and-Execute (2) and ReWOO in [`../more_agentic_concepts/04_rewoo_pattern.py`](../more_agentic_concepts/04_rewoo_pattern.py) address this).
- ❌ Can loop or drift without step limits and good stop conditions.

### Production equivalents
Native tool calling in LLM APIs, run in a loop; LangGraph's prebuilt ReAct agent; agent SDKs from model providers. See also [`../rag_pipelines/04_agentic_rag.py`](../rag_pipelines/04_agentic_rag.py) for ReAct applied to retrieval.

---

## 2. Plan-and-Execute — `02_plan_and_execute.py`

### What it is
Split the agent into two roles:
1. A **planner** reads the task once and writes an ordered list of steps.
2. An **executor** works through the steps one by one, often with a cheaper model or plain code.

```
 task ──► PLANNER ──► [step 1, step 2, step 3] ──► EXECUTOR ──► results ──► summary
          (1 big-model call)                      (per step, can be cheap)
```

Compared with ReAct, the agent **thinks once up front** instead of before every action.

### How the script implements it
- `make_plan(task)` returns three fixed steps: requirements → outline → edge cases and summary.
- `execute_step()` marks each step `[Completed]`.
- `plan_and_execute()` returns the plan, an execution log and a summary joined with `|`.

### Use cases
- **Multi-step but predictable tasks**: "Build a webhook retry worker", "write a migration plan", "produce a weekly report".
- **Long tasks** where calling a large model before every step would be too slow or costly.
- **Transparency**: showing the user the plan *before* doing the work builds trust and allows corrections.

### Trade-offs
- ✅ Cheaper and faster than ReAct for long tasks, and the plan is reviewable.
- ❌ **Brittle when reality differs from the plan.** If step 1 reveals something unexpected, a static plan ploughs on regardless. The fix is **re-planning** after each step or on failure: see [`../more_agentic_concepts/05_adaptive_replanning.py`](../more_agentic_concepts/05_adaptive_replanning.py).
- Steps in this demo are independent strings. Real plans often need **dependencies** ("step 3 uses the output of step 1").

### Production equivalents
LangGraph plan-and-execute templates, the planner/executor split in many coding agents, and task-list ("todo") tools in agent frameworks. Related research: *Plan-and-Solve Prompting* (Wang et al., 2023).

---

## 3. Reflection & Revision — `03_reflection_and_revision.py`

### What it is
The agent **reviews its own output against explicit criteria and improves it** before returning it:

```
 draft ──► critique (list of issues) ──► issues? ──yes──► revise ──► critique again …
                                            │
                                            no
                                            ▼
                                       final output
```

Related research includes *Self-Refine* (Madaan et al., 2023) and *Reflexion* (Shinn et al., 2023). The critic can be the same model with a "reviewer" prompt, a different model, or deterministic checks such as tests, linters or schema validators.

### How the script implements it
- `generate_draft()` writes a weak first draft: *"Use caching for X. It makes things faster."*
- `critique_draft()` applies two rules: it must mention TTL or invalidation, and it must be at least 15 words.
- `revise_draft()` appends the missing guidance.
- `run_with_reflection(max_revisions=2)` loops until the critique is empty or the revision budget runs out, keeping a `history` of each round.

Output: the draft fails both checks, is revised once, and then passes, giving **2 rounds** in the history.

### Use cases
- **Writing**: documentation, emails, reports checked against a style guide or checklist.
- **Code generation**: generate → run tests or linter → fix the failures. Deterministic critics are the most reliable.
- **Structured output**: generate JSON → validate against a schema → repair.
- **High-stakes answers**: check for missing caveats, unsupported claims or policy violations.

### Trade-offs
- ✅ Often noticeably improves quality, especially with **specific, checkable criteria**.
- ❌ Each round adds latency and cost. Always cap the rounds.
- ❌ A model critiquing itself can share its own blind spots. External signals (tests, validators, a different model) make stronger critics.

See also the evaluator-optimizer loop in [`../more_agentic_concepts/03_evaluator_optimizer_loop.py`](../more_agentic_concepts/03_evaluator_optimizer_loop.py), which is the same idea with a separate evaluator.

---

## 11. Goal-Seeking Loop — `11_goal_seeking_loop_agent.py`

### What it is
An agent that keeps acting until a **measurable goal** is reached, protected by a **budget** so it can never run forever:

```
 while not goal_met and iterations < budget:
     act (e.g. add tests)
     measure (e.g. coverage)
 report: goal_met? final value? trace
```

The two ingredients that make this safe and useful:
1. A **checkable success condition** (coverage ≥ 80%, all tests pass, latency < 200 ms).
2. A **stop guard** (max iterations, max cost, max time).

### How the script implements it
- `run_goal_loop(target_coverage=80, max_iterations=5)` starts at 35% coverage.
- Each iteration checks the goal, and if it isn't met, "adds unit tests" (+20%).
- The trace shows 35 → 55 → 75 → 95, then `goal_reached` at iteration 4. `goal_met` is reported explicitly, so callers know whether the loop succeeded or simply ran out of budget.

Try `run_goal_loop(target_coverage=100, max_iterations=2)` to see the budget stop the loop with `goal_met: False`.

### Use cases
- **Coding agents**: keep fixing until the test suite passes.
- **Optimisation**: tune a query or configuration until latency or cost targets are met.
- **Data quality**: clean records until validation errors reach zero.
- **Autonomous research**: keep searching until N credible sources are found.

### Trade-offs
- ✅ Simple to reason about, with a clear definition of done.
- ❌ Agents can **game the metric** (e.g. write trivial tests that raise coverage without testing anything). Pair the loop with review or reflection (3).
- ❌ Without a budget, a goal that can't be reached means an infinite loop and an unbounded bill.

---

# Capabilities

## 4. Tool Use / Function Calling — `04_tool_use_function_calling.py`

### What it is
The mechanism behind almost every agent. The LLM **does not run code**: it outputs a **structured request** (tool name plus JSON arguments), your application **executes** the matching function, and the result is fed back to the model.

```
 LLM output:   {"name": "convert_currency", "arguments": {"amount": 5000, "from_curr": "INR", "to_curr": "USD"}}
                     │
 your code:    TOOLS["convert_currency"](**arguments)   → {"converted": 60.0}
                     │
 back to LLM:  "5000 INR is about 60 USD"
```

Tools are described to the model with a **name, a description and a JSON Schema** of their parameters. That description is what the model uses to decide when and how to call each tool.

### How the script implements it
- Two tools: `convert_currency()` (fixed exchange rates) and `get_service_status()` (a mock status table).
- `TOOLS` is the **registry** that maps names to functions.
- `dispatch_tool_call()` looks up the function, calls it with `**arguments`, and wraps the result as `{"ok": True, "tool": …, "output": …}`. Unknown tool names return `{"ok": False, …}` instead of crashing.

### Use cases
- **Live data**: weather, stock prices, order status, service health.
- **Exact computation**: currency conversion, pricing and tax. LLMs are unreliable at arithmetic.
- **Actions**: create a ticket, send a message, update a CRM record (combine with HITL (8)).
- **Retrieval**: "search the knowledge base" is itself just a tool (see Agentic RAG).

### Production considerations
- **Validate arguments** before executing. In this demo, a call with a wrong or missing argument raises a `TypeError` that `dispatch_tool_call` doesn't catch. Validate against the JSON Schema and return a structured error the model can read and correct (see [`../more_agentic_concepts/09_error_aware_tool_contracts.py`](../more_agentic_concepts/09_error_aware_tool_contracts.py)).
- **Write good tool descriptions**: they are effectively prompts, and they determine whether the model picks the right tool.
- **Least privilege**: expose only the tools a given agent needs.
- **Standard protocols**: the **Model Context Protocol (MCP)** lets one set of tools be shared across many AI applications.

---

## 9. Memory-Augmented Agent — `09_memory_augmented_agent.py`

### What it is
An agent that **remembers across turns and sessions** by combining several kinds of memory, modelled loosely on human memory:

| Memory | Holds | Lifetime | In the script |
|--------|-------|----------|---------------|
| **Working / session** | The current conversation | One session | `session_messages` |
| **Semantic (facts)** | Stable facts and preferences ("prefers TypeScript") | Long-term | `long_term_facts` |
| **Episodic** | Summaries of past interactions and outcomes ("last time, user wanted small functions") | Long-term | `episodic_log` |
| *Procedural* | Learned rules and how-tos | Long-term | see [`../more_agentic_concepts/06_procedural_memory.py`](../more_agentic_concepts/06_procedural_memory.py) |

### How the script implements it
- `remember_fact("language", "TypeScript")` stores a preference.
- `record_episode("User prefers strict typing and small functions.")` stores an episode summary.
- `chat()` reads both: it picks the language from facts and adds the **most recent** episode as context, then logs the exchange to session memory.

Output: `[TypeScript Agent] (Prior note: User prefers strict typing and small functions.) Handled: '…'`. The agent's behaviour is shaped by memory without the user repeating themselves.

### Use cases
- **Personal and coding assistants**: remember the stack, style preferences and project conventions.
- **Customer support**: recall previous tickets and what fixed them.
- **Long-running agents**: record what was tried and failed, so they don't repeat mistakes.

### Production considerations
- Using only the **last** episode is simple but limited. Real systems **retrieve relevant episodes** with vector search.
- Memory needs **write policies** (what is worth remembering?), **update and expiry** (preferences change), and **user control** (view and delete). It is personal data.
- See [`../ai_rag_concepts/09_agent_memory_types.py`](../ai_rag_concepts/09_agent_memory_types.py) for buffer vs sliding window vs fact memory.

---

# Coordination

## 5. Router / Triage — `05_router_triage_pattern.py`

### What it is
A lightweight **classifier at the front door** that sends each request to the right **specialised handler**: a different prompt, model, toolset, agent or human team.

```
                     ┌──► billing_handler       (invoice, refund, charge…)
 message ──► ROUTER ─┼──► tech_support_handler  (error, timeout, 500, api…)
                     └──► general_handler       (everything else)
```

Specialists do better than one generalist because each gets a **focused prompt, the right tools and only the permissions it needs**.

### How the script implements it
- `route_request()` checks keyword lists in order: billing first, then tech support, then general.
- `handle_message()` returns the chosen `handler` and its canned reply.
- The three sample messages each land in a different handler.

### Use cases
- **Customer-support triage**: billing vs technical vs sales vs account.
- **Model routing for cost**: simple questions to a small, fast model; hard ones to a large model.
- **Intent routing in assistants**: "search docs" vs "file a ticket" vs "summarise this".
- **Escalation**: detect angry or high-value customers and route them to a human.

### Trade-offs and pitfalls
- ✅ Simple, cheap, and specialists are easier to test separately.
- ❌ **Order and substring matching matter.** Keywords are checked with `in`, so `"plan"` matches "ex**plan**ation" and `"api"` matches "r**api**d", and a message mentioning both a refund and an API error always goes to billing because billing is checked first.
- Production routers use an **LLM or embedding classifier** with a confidence score, and route low-confidence cases to a general handler or ask a clarifying question.
- Log every routing decision: misroutes are the first thing to check when quality drops.

See also Modular and Adaptive RAG ([`../rag_pipelines/03_modular_rag.py`](../rag_pipelines/03_modular_rag.py), [`../rag_pipelines/07_adaptive_rag.py`](../rag_pipelines/07_adaptive_rag.py)) for routing applied to retrieval.

---

## 6. Multi-Agent Collaboration — `06_multi_agent_collaboration.py`

### What it is
Several agents, each with a **distinct role**, work on a task by reading and writing a **shared state** in sequence:

```
 state {feature}
   │
   ▼  Planner   writes  spec        "Implement safe retry helper … max 3 attempts"
   ▼  Coder     writes  snippet     def retry_call(fn, attempts=3): …
   ▼  Reviewer  writes  review_passed, review_notes
```

The value comes from **role separation**: a reviewer prompted to look for problems catches issues the coder, focused on producing code, misses.

### How the script implements it
- `planner_agent()` writes a spec into `state`.
- `coder_agent()` writes a code snippet (a bounded retry helper).
- `reviewer_agent()` checks the snippet for a retry limit (`attempts`) and a final `raise`, then sets `review_passed` and `review_notes`.
- The `__main__` block runs the three in order over one `state` dict.

### Use cases
- **Software development**: planner → coder → tester → reviewer.
- **Content**: researcher → writer → editor → compliance reviewer.
- **Analysis**: data puller → analyst → fact-checker → report writer.

### Trade-offs
- ✅ Each agent has a smaller, focused prompt, and review catches errors.
- ❌ More LLM calls; information is lost if the shared state is loosely defined. Use explicit, typed fields.
- The reviewer here checks for keywords. Real reviewers **run the code or tests**, which is a far stronger signal.

Compare with [`../ai_rag_concepts/11_multi_agent_handoffs.py`](../ai_rag_concepts/11_multi_agent_handoffs.py) (researcher → verifier → writer) and the Supervisor pattern (7), where a manager decides who works rather than a fixed pipeline.

---

## 7. Supervisor-Worker (Hierarchical) — `07_supervisor_worker_pattern.py`

### What it is
A **supervisor** (orchestrator) receives the task, decides which **workers** are needed, delegates sub-tasks to them, and **merges** their outputs into one result.

```
                     ┌──► DocsWorker      ──► "setup steps for SSO onboarding"
 task ──► SUPERVISOR ┤                                                     ├──► merged report
                     └──► SecurityWorker  ──► "verified auth & least-privilege rules"
```

How it differs from the other coordination patterns:
- **Router (5)** picks **one** handler.
- **Collaboration (6)** passes work along a **fixed pipeline**.
- **Supervisor (7)** **fans out** to several workers (often in parallel) and **combines** the results. The supervisor can also inspect results and send work back.

### How the script implements it
- Two worker functions: `docs_worker()` and `security_worker()`.
- `SupervisorAgent.handle_task()` assigns both workers (the list is fixed here), collects their outputs by role, and joins them into `final_report`.

### Use cases
- **Research**: split a question into sub-topics, research each in parallel, synthesise.
- **Code changes across a system**: a backend worker, a frontend worker and a test worker, coordinated by a lead.
- **Due diligence and audits**: legal, security and financial reviewers working on the same document.
- **Incident response**: one worker checks logs, another metrics, another recent deploys.

### Production considerations
- In real systems the supervisor (an LLM) **chooses workers dynamically** based on the task, rather than using a fixed list.
- Independent workers should **run in parallel** (see [`../more_agentic_concepts/02_parallelization_voting.py`](../more_agentic_concepts/02_parallelization_voting.py)).
- Give each worker an **isolated, minimal context** ([`../more_agentic_concepts/07_context_isolation_compression.py`](../more_agentic_concepts/07_context_isolation_compression.py)).
- Merging is the hard part: deduplicate, resolve contradictions, and attribute each part to its worker.

---

# Safety & control

## 8. Human-in-the-Loop (HITL) — `08_human_in_the_loop.py`

### What it is
The agent **proposes** actions, and those above a **risk or cost threshold pause until a human approves or rejects them**. Low-risk actions run automatically, so humans only see what matters.

```
 propose(action, cost) ──► risky? ──no──► execute automatically
                              │
                             yes
                              ▼
                  paused_for_approval ──► human: approve ──► execute
                                                 reject  ──► stop, record reason
```

### How the script implements it
- `propose_action()` marks an action as `requires_approval` if it costs **more than $100** or is on a sensitive list (`delete_cluster`, `send_external_email`).
- `execute_with_hitl()` runs it immediately if approval isn't needed. Otherwise it returns `paused_for_approval` with a human-readable `prompt`, until called again with `human_decision="approve"` or `"reject"`.
- The demo shows all three paths: a $0 cache refresh auto-runs, a $250 refund pauses, then the refund runs after approval.

### Use cases
- **Financial actions**: refunds, payments, purchase orders above a limit.
- **Infrastructure**: deleting resources, production deploys, scaling down databases.
- **External communication**: emails to customers, social posts, legal notices.
- **Data changes**: bulk updates or deletes, permission changes.

### Design guidance
- Base thresholds on **impact and reversibility**, not just cost.
- The approval prompt should state **what, why, the scope and how to undo it** (see [`../agentic_design_system/06_agentic_ui_state_and_gate.py`](../agentic_design_system/06_agentic_ui_state_and_gate.py)).
- The paused state must be **persisted** so the workflow can resume hours later (see [`../more_agentic_concepts/08_checkpointing_replay.py`](../more_agentic_concepts/08_checkpointing_replay.py)).
- Log who approved what and when, for audit.
- Watch for **approval fatigue**: if everything needs approval, people stop reading. Tune thresholds so only meaningful actions pause.

---

## 10. Guardrailed Agent — `10_guardrailed_agent.py`

### What it is
**Three independent checkpoints** around the agent, so that no single failure leads to harm (defence in depth):

```
 user prompt ──► [1. INPUT guardrail] ──► agent ──► [2. TOOL guardrail] ──► run tool
                     block harmful            allow-list of            │
                     requests                 permitted commands       ▼
                                                     [3. OUTPUT guardrail] ──► user
                                                       redact secrets / PII
```

### How the script implements it
1. `input_guardrail()` blocks prompts containing dangerous phrases (`drop table`, `rm -rf`, `ignore safety`).
2. `tool_guardrail()` allows only commands in `ALLOWED_COMMANDS` (`status`, `uptime`, `list_pods`). This is an **allow-list**: anything not listed is denied.
3. `output_guardrail()` replaces a known secret (`secret_token_123`) with `[REDACTED_SECRET]`.

The demo shows one request blocked at each of the first two layers, and one allowed request whose output is redacted.

### Use cases
- **Ops and DevOps agents**: only read-only commands unless escalated.
- **Customer-facing assistants**: block abuse and injection, and never leak internal data or credentials.
- **Data agents**: only `SELECT` queries; mask PII columns in results.

### Production considerations
- **Allow-lists beat deny-lists.** The input deny-list is easy to bypass (rephrasing, other languages, encodings), but the tool allow-list fails closed. The allow-list on actions is the guardrail that really protects you.
- Output redaction should use **pattern-based secret and PII detection**, not one hard-coded string.
- Enforce guardrails in **code, outside the model**. Instructions in the prompt ("never run rm -rf") are not a security boundary.
- See [`../ai_rag_concepts/07_prompt_and_output_guardrails.py`](../ai_rag_concepts/07_prompt_and_output_guardrails.py) for injection checks, PII redaction and JSON validation, and [`../more_agentic_concepts/10_tool_sandboxing_dry_run.py`](../more_agentic_concepts/10_tool_sandboxing_dry_run.py) for permission scopes and dry runs.

---

## Choosing patterns

| Your situation | Start with | Add |
|----------------|-----------|-----|
| Answers need a few lookups, order unknown in advance | ReAct (1) | Tool Use (4), step cap |
| Long task, steps known up front | Plan-and-Execute (2) | Adaptive re-planning |
| Output quality is critical | Reflection (3) | Deterministic checks (tests, schemas) |
| Success is a number you can measure | Goal-Seeking (11) | Budget, plus review against metric gaming |
| Many request types | Router (5) | Specialist agents |
| Distinct roles (build vs review) | Collaboration (6) | Typed shared state |
| Work splits into independent parts | Supervisor-Worker (7) | Parallel execution |
| Returning users, personalisation | Memory (9) | Retrieval over episodes |
| Any action with real-world impact | HITL (8) + Guardrails (10) | Audit log, dry runs |

**Rule of thumb:** use the **simplest** thing that works. A single LLM call with good retrieval beats an agent for most Q&A. Move to workflows (fixed chains, routing) next, and only use fully autonomous loops when the steps genuinely can't be known in advance.

---

## Moving from demo to production

| Demo stand-in | Production replacement |
|---------------|-----------------------|
| `if/else` decision logic | LLM with native tool calling, with the trace logged |
| Dict-based tool registry | Tool definitions with JSON Schema; MCP servers for shared tools |
| Python dict `state` | Typed state (Pydantic/dataclasses) persisted in a checkpointer |
| In-memory memory store | Database plus vector store with retention policies |
| Keyword router | LLM or embedding classifier with confidence thresholds |
| String-match guardrails | Allow-listed tools, sandboxing, PII/secret detectors, policy engine |
| `human_decision` argument | Approval UI, Slack/Teams approval, or ticket workflow, with audit log |

Frameworks that implement these patterns: **LangGraph**, **CrewAI**, **Microsoft AutoGen / Semantic Kernel**, **LlamaIndex agents**, and model-provider **agent SDKs**. Observability tools (LangSmith, Langfuse, Arize Phoenix) record traces of every thought, tool call and result.

---

## How to run

**Requirements:** Python **3.10+** (the scripts use `X | None` and `list[str]` type hints). No third-party packages.

From the repository root:

```bash
python agentic_ai_patterns/01_react_pattern.py
python agentic_ai_patterns/02_plan_and_execute.py
# ...and so on for 03–11
```

Each script prints its trace (thoughts, actions, observations, approvals, iterations) as well as the result. Change the inputs, thresholds and budgets at the bottom of each file to see how behaviour changes.

### Related folders
- [`../more_agentic_concepts/`](../more_agentic_concepts/): workflow patterns (chaining, parallelisation, evaluator-optimizer, ReWOO), re-planning, procedural memory, checkpointing, tool contracts and sandboxing.
- [`../agentic_design_system/`](../agentic_design_system/): making a UI design system usable by agents, and designing UIs for agents.
- [`../ai_rag_concepts/`](../ai_rag_concepts/): memory, planning, multi-agent handoffs and guardrails in a RAG context.
- [`../rag_pipelines/`](../rag_pipelines/): Agentic, Corrective, Self- and Adaptive RAG.
