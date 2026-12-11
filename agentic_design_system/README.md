# Agentic Design System

Seven standalone Python scripts showing how to make a **UI design system usable by AI agents**, and how to design **user interfaces for agentic AI**.

AI coding assistants and generative-UI agents now write a large share of front-end code. Without guidance they hard-code colours, invent components, ignore accessibility and drift from the brand. An *agentic design system* turns the design system's rules into **machine-readable data and checks** that an agent can query, follow and be validated against.

All scripts are dependency-free and use mock data. This README explains **each concept, how the script implements it, real-world use cases, pitfalls and production equivalents**.

---

## Contents

- [Two sides of "agentic design system"](#two-sides-of-agentic-design-system)
- [Quick reference](#quick-reference)
- **Making the design system agent-readable**
  1. [Semantic token resolution](#1-semantic-token-resolution--01_semantic_token_resolutionpy)
  2. [Component contract validation](#2-component-contract-validation--02_component_contract_validatorpy)
  3. [Layered, path-scoped context](#3-layered-path-scoped-context--03_layered_scoped_contextpy)
  4. [Component & flow knowledge graph](#4-component--flow-knowledge-graph--04_component_flow_graphpy)
  5. [Drift detection & graduated trust](#5-drift-detection--graduated-trust--05_drift_detection_and_trustpy)
- **Designing UIs for agents**
  6. [Agentic UI state & approval gate](#6-agentic-ui-state--approval-gate--06_agentic_ui_state_and_gatepy)
  7. [Intent-matched widgets & accessibility](#7-intent-matched-widgets--accessibility--07_intent_widget_and_a11ypy)
- [End-to-end: an agent changes a button colour](#end-to-end-an-agent-changes-a-button-colour)
- [Moving from demo to production](#moving-from-demo-to-production)
- [How to run](#how-to-run)

---

## Two sides of "agentic design system"

| Side | Question it answers | Concepts |
|------|--------------------|----------|
| **Design system → agent** | How does an AI agent *use* our design system correctly when it generates or edits UI code? | 1–5 |
| **Agent → user interface** | How should a UI *show* an agent's work, so users understand it, stay in control, and can access it? | 6–7 |

```
            ┌─────────────── DESIGN SYSTEM (source of truth) ────────────────┐
            │ tokens (1)   component contracts (2)   rules (3)   graph (4)  │
            └──────────────┬─────────────────────────────────────┬──────────┘
                           │ query / follow                      │ validate
                           ▼                                     ▼
                  AI coding / generative-UI agent ──► code ──► drift check (5)
                                                               │
                                       graduated trust: suggest / PR / human approval
                           │
                           ▼  the agent's own UI
              goal + step ledger + approval gate (6)   intent-matched widgets + a11y (7)
```

**Why agents need this more than humans do:** a human designer absorbs conventions over months. An agent starts every session with **only what is in its context window**. Whatever isn't written down, machine-readable and checkable effectively doesn't exist for the agent.

---

## Quick reference

| # | Concept | Problem it solves | Script |
|---|---------|-------------------|--------|
| 1 | Semantic token resolution | Agents hard-code `#2563eb`, which breaks theming and dark mode | `01_semantic_token_resolution.py` |
| 2 | Component contract validation | Agents invent components, wrong variants or missing props | `02_component_contract_validator.py` |
| 3 | Layered, path-scoped context | Dumping every rule into context wastes tokens and confuses the agent | `03_layered_scoped_context.py` |
| 4 | Component & flow graph | Agents change a token without knowing which screens it affects | `04_component_flow_graph.py` |
| 5 | Drift detection & graduated trust | Off-system code creeps in; unclear what agents may change unsupervised | `05_drift_detection_and_trust.py` |
| 6 | Agentic UI state & gate | Users can't see what the agent understood, did or is about to do | `06_agentic_ui_state_and_gate.py` |
| 7 | Intent widgets & a11y | Generated UIs pick the wrong component and ignore accessibility | `07_intent_widget_and_a11y.py` |

---

# Making the design system agent-readable

## 1. Semantic token resolution — `01_semantic_token_resolution.py`

### What it is
**Design tokens** are named design decisions (colours, spacing, typography, radii) stored as data instead of being scattered as raw values through the code. Mature systems use **tiers**:

```
 PRIMITIVE (raw palette)         SEMANTIC (intent)                 COMPONENT (optional)
 palette.blue.600 = #2563eb  ◄── color.action.primary (light)  ◄── button.primary.bg
 palette.blue.400 = #60a5fa  ◄── color.action.primary (dark)
 scale.space.4    = 16px     ◄── space.card.padding (light)
 scale.space.6    = 24px     ◄── space.card.padding (dark)
```

- **Primitives** say *what* the value is ("blue 600").
- **Semantic tokens** say *what it's for* ("the primary action colour").
- **Themes** are just different mappings from semantic tokens to primitives.

Agents (and people) should use **semantic** tokens. Then dark mode, rebranding and white-labelling are a change to the mapping, not a search-and-replace across thousands of files.

### How the script implements it
- `PRIMITIVES`: raw values (`palette.*`, `scale.space.*`).
- `THEMES`: `light` and `dark` mappings from semantic token names to primitive names.
- `resolve_token(token_name, theme)` follows semantic → primitive → value and returns every hop (`token`, `primitive`, `resolved_value`). Showing the chain makes the result explainable.

Output: `color.action.primary` resolves to `#2563eb` in light mode and `#60a5fa` in dark mode. The **same token name** gives the right colour in each theme.

### Use cases
- **AI code generation**: the agent asks "what's the token for a primary action?" and writes `var(--color-action-primary)` instead of a hex value.
- **Theming**: light/dark, high-contrast, per-brand or per-tenant themes.
- **Design-to-code handoff**: the same token names in the design tool and in code.
- **Explaining values**: "why is this button blue?" → traced through the chain.

### Pitfalls shown by the demo
- An **unknown theme silently falls back to `light`** (`THEMES.get(theme, THEMES["light"])`). An agent asking for `"high_contrast"` would get light-theme values with no warning. Prefer an explicit error.
- If a semantic token points to a **missing primitive**, the function still returns `ok: True` with `resolved_value: None`. Validate the whole chain.

### Production equivalents
The W3C Design Tokens Community Group format (JSON), Style Dictionary or Tokens Studio to transform tokens into CSS variables, Tailwind config, iOS/Android resources and so on, and design-tool variables kept in sync with code.

---

## 2. Component contract validation — `02_component_contract_validator.py`

### What it is
A **contract** is a machine-readable description of each approved component: **what it's for (intent), allowed variants, required props and constraints**. Before an agent's UI is rendered or committed, it is **validated against the contract**:

```
 Banner contract
   intent:          "Display high-visibility status or policy notices at section/page top."
   variants:        info | warning | danger
   required_props:  variant, message
   max_actions:     2

 agent proposes: Banner { variant: "neon_flash", actions: [a1, a2, a3] }
 validator:      ✗ missing 'message'   ✗ invalid variant   ✗ 3 actions > max 2
```

The **`intent`** field matters especially for agents: it tells the model *when* to use the component, not just *how*.

### How the script implements it
- `COMPONENT_CONTRACTS` defines `Banner` and `PrimaryButton`.
- `validate_component_spec(component, props)` checks, in order:
  1. the component exists in the **approved registry** (otherwise: *"Component not in approved system registry"*);
  2. all **required props** are present and non-empty;
  3. the **variant** is allowed;
  4. the number of **actions** is within `max_actions`.
- It returns **all** errors at once, not just the first. That matters for agents: they can fix everything in one retry instead of one error per round trip.

### Use cases
- **Generative UI**: validate the component tree an LLM produces before rendering it to users.
- **AI coding assistants**: a pre-commit or CI check that generated JSX/TSX uses only approved components and props.
- **Self-correction loops**: feed the error list back to the agent (see the evaluator-optimizer in [`../more_agentic_concepts/03_evaluator_optimizer_loop.py`](../more_agentic_concepts/03_evaluator_optimizer_loop.py)).
- **Governance**: stop one-off "CustomFloatingCard" components from multiplying.

### Pitfalls
- The variant is only checked when `variant` is a *required* prop. An optional but invalid variant would pass. Check whenever the prop is present.
- Keep contracts **generated from the real component source** (TypeScript prop types, Storybook metadata) so they can't drift from the code.

### Production equivalents
TypeScript prop types plus JSON Schema, Storybook component metadata, Custom Elements Manifest for web components, and design-system documentation or MCP servers that expose component specs to coding agents.

---

## 3. Layered, path-scoped context — `03_layered_scoped_context.py`

### What it is
Give the agent the **right rules for the file it is working on**, and nothing else:

```
 Layer 1: ALWAYS-ON rules        → every task
   • Use semantic design tokens only; never hardcode raw hex colours.
   • Ensure keyboard focus indicators and clear labels on interactive controls.

 Layer 2: PATH-SCOPED rules      → only when the target file matches
   src/checkout/ → • Show clear price and refund terms before submit actions.
                   • Require explicit confirmation on payment or subscription changes.
   src/docs/     → • Keep headings hierarchical (h1 → h2 → h3) and include copyable code snippets.
```

Loading every rule for every task wastes context tokens and, worse, **gives the model irrelevant instructions it may wrongly apply** (checkout confirmation rules on a docs page).

### How the script implements it
- `ALWAYS_ON_RULES`: a global list.
- `PATH_SCOPED_RULES`: a dict of path prefix → rules.
- `assemble_agent_context(target_path)` always includes global rules, plus the rules of **every prefix the path starts with**.

Output: `src/checkout/PaymentSummary.tsx` gets the 2 global rules plus the 2 checkout rules. `src/docs/ApiGuide.tsx` gets the 2 global rules plus 1 docs rule.

### Use cases
- **AI coding assistants in a monorepo**: different rules for `payments/`, `marketing/`, `admin/`, `mobile/`.
- **Regulated areas**: extra compliance rules only where they apply (checkout, health data, consent flows).
- **Team ownership**: each team maintains the rules for its own folder.

### Real-world equivalents
This is how agent instruction files work today: a root `CLAUDE.md` / `AGENTS.md` plus nested ones in sub-folders, editor rule files scoped by glob patterns, and path-specific instruction files for coding assistants.

### Design guidance
- Decide the **precedence** when scopes overlap or conflict (usually the most specific wins), and make it explicit.
- Keep each rule **short, specific and checkable** ("never hardcode hex colours"). Vague rules ("make it look nice") don't change agent behaviour.
- Back critical rules with **automated checks** (concept 5). Rules in context are guidance; checks are enforcement.

---

## 4. Component & flow knowledge graph — `04_component_flow_graph.py`

### What it is
A graph linking **tokens → components → user flows**, so an agent (or a person) can answer *"if I change this, what is affected?"* **before** making the change.

```
 color.action.primary ─USED_BY→ ConfirmButton ─PART_OF→ CheckoutFlow
 space.card.padding   ─USED_BY→ AccountCard   ─PART_OF→ BillingOverviewFlow
```

Changing `color.action.primary` looks like a small colour tweak, but the graph shows it affects the **Confirm button in the checkout flow**, a revenue-critical path that deserves extra review and visual testing.

### How the script implements it
- `GRAPH_EDGES`: `(source, relation, target)` triples.
- `query_impact(node)` returns:
  - `direct_links`: edges leaving the node (token → component);
  - `downstream_links`: edges leaving each direct target (component → flow).

### Limitation to notice
The traversal is **fixed at two levels**. Real dependency chains are deeper (token → primitive component → composite component → page → flow), so production impact analysis uses a **recursive / breadth-first traversal** with cycle detection. See [`../rag_pipelines/08_graph_rag.py`](../rag_pipelines/08_graph_rag.py) for multi-hop traversal and why hop depth matters.

### Use cases
- **Impact analysis before an agent edits** a token or component: which screens and flows change?
- **Scoping visual regression tests**: only screenshot-test the affected flows.
- **Risk-based approval**: changes touching checkout or auth flows go to human review (concept 5).
- **Deprecation**: find every flow still using a component before removing it.

### Production equivalents
Built from static analysis of the codebase (imports, token usage) plus design-tool usage data, stored in a graph database or as JSON, and exposed to agents as a tool ("what uses X?").

---

## 5. Drift detection & graduated trust — `05_drift_detection_and_trust.py`

### What it is
Two complementary ideas:

**Drift detection** scans UI code for values that **bypass the design system**: raw hex colours, inline styles, magic numbers, unapproved components. It reports each finding with a remediation.

**Graduated trust** decides **how much autonomy the agent gets for each kind of change**:

| Change category | Execution mode | Meaning |
|-----------------|---------------|---------|
| `low_risk_docs_fix` | `auto_pr_draft` | The agent may open a draft PR by itself |
| `token_swap_suggestion` | `suggest_only` | The agent may only suggest; a human applies it |
| `new_component_or_breaking_change` | `human_approval_required` | Must be explicitly approved |
| *anything unknown* | `human_approval_required` | **Fail closed**: the strictest mode by default |

### How the script implements it
- `detect_ui_drift(code_snippet)`:
  - finds raw hex colours with the regex `#[0-9a-fA-F]{3,8}`;
  - flags inline `style={{…}}` props.
- `evaluate_writeback(change_category)` looks up the trust level, and **unknown categories default to `human_approval_required`**. This is the correct, safe default.

The sample `<button style={{ backgroundColor: "#2563eb", color: "#ffffff" }}>` produces three findings: two raw colours and one inline style.

### What to notice
Both hex findings suggest `color.action.primary`, but `#ffffff` (white text) is **not** the action colour. Good remediation does a **reverse lookup** through the token system (concept 1): `#2563eb` → `palette.blue.600` → `color.action.primary` (light theme), while `#ffffff` maps to a text-on-action token. Precise remediation is what makes auto-fixes safe enough to trust.

Also note the regex can produce **false positives** (e.g. a CSS ID like `#add` or `#bead`). Scan parsed style values, not raw text, in production.

### Use cases
- **CI checks** on every PR, human- or agent-authored.
- **Continuous agents** that scan the codebase and propose fixes for drift.
- **Rolling out autonomy safely**: start agents at `suggest_only`, and promote categories to `auto_pr_draft` as their acceptance rate proves reliable.
- **Design-system adoption metrics**: track drift counts per team over time.

### Production equivalents
Stylelint and ESLint rules that ban raw colours and inline styles, design-system lint plugins, codemods for automated migration, and branch protection plus required reviews to enforce the trust levels.

---

# Designing UIs for agents

## 6. Agentic UI state & approval gate — `06_agentic_ui_state_and_gate.py`

### What it is
A **structured state model for the UI of an agent**, so users can always answer three questions:

| Question | UI element | In the script |
|----------|-----------|---------------|
| *Did it understand me?* | **Understood goal**, restated in the agent's words | `understood_goal` |
| *What is it doing?* | **Step ledger**, with each step's status (done / running / waiting / failed) | `step_ledger` |
| *What is it about to do that matters?* | **Approval gate**, with action, scope, consequence and choices | `approval_gate` |

```
 Goal: Update primary button token and publish release notes
 ┌──────────────────────────────────────────────────────────────┐
 │ ✓ Resolve semantic token                                    │
 │ ✓ Validate component props                                  │
 │ ⏸ Publish npm design-system package     waiting approval    │
 └──────────────────────────────────────────────────────────────┘
 ⚠ Approve publish_package@2.4.0 to @acme/ui-tokens?
   Consequence: Publishes new version to registry for downstream apps
   [ Approve ]  [ Reject ]
```

### How the script implements it
- `build_agent_ui_state(goal, steps, pending_action)` returns a plain dict the front end can render.
- An approval gate is created **only** when `pending_action.high_impact` is true, so low-impact steps don't interrupt the user.
- The gate always carries **action, scope and consequence**. Missing fields fall back to `"unspecified"` and `"Modifies live state"` rather than being omitted, so the user is never shown an empty prompt.

### Use cases
- **Coding agents**: show the plan, the files changed so far, and ask before pushing or publishing.
- **Ops copilots**: show diagnostic steps and gate restarts or rollbacks.
- **Business-process agents**: gate payments, emails to customers and contract changes.
- **Any long-running agent task**, where users need to check progress and step in.

### Design principles
- **Restate the goal** so misunderstandings are caught before work starts.
- **Make progress visible and interruptible**: users should be able to stop or redirect at any step.
- **Explain consequences in plain language**, including scope ("@acme/ui-tokens"), reach ("downstream apps") and reversibility.
- Keep approvals **rare and meaningful** to avoid approval fatigue (see [`../agentic_ai_patterns/08_human_in_the_loop.py`](../agentic_ai_patterns/08_human_in_the_loop.py)).
- Separate **state (data)** from **presentation**: this dict can drive a web UI, a chat message or a Slack approval card.

---

## 7. Intent-matched widgets & accessibility — `07_intent_widget_and_a11y.py`

### What it is
In **generative UI**, the agent doesn't just reply in text: it picks a **UI component suited to the user's intent** (a comparison table, a confirmation dialog, a status timeline). Every widget in the registry carries **accessibility requirements**, so AI-generated interfaces stay usable for everyone, including keyboard and screen-reader users.

| Intent | Widget | Accessibility requirements |
|--------|--------|---------------------------|
| `comparison` | `ComparisonTable` | Semantic table headers (`th` / `scope`); keyboard-scrollable container |
| `action_confirmation` | `ConfirmationDialog` | Trap focus while open; explicit Cancel/Confirm labels; Escape closes |
| `status_feed` | `StatusTimeline` | `aria-live="polite"` for updates; don't rely on colour alone for status |

### How the script implements it
- `WIDGET_REGISTRY` maps an intent to a widget and its accessibility checklist.
- `select_widget_for_intent(intent)` returns the widget plus its `accessibility_requirements`, ready to be attached to the generation prompt or checked afterwards.

### What to notice
An **unknown intent silently falls back to `StatusTimeline`**. If the classifier returns `"chart"`, the user gets a status timeline with no warning. Better options: fall back to a plain, accessible **text response**, or return an explicit "no matching widget" so the agent can choose differently.

### Use cases
- **Chat assistants with rich responses**: show plans as comparison tables, flights as cards, risky actions as confirmation dialogs.
- **Internal copilots and dashboards** that generate views on demand.
- **Accessibility compliance** (WCAG 2.1/2.2 AA, which many organisations are legally required to meet): requirements travel *with* the component, so every generated instance follows them.

### Production considerations
- Intent detection is usually an **LLM classification or tool-choice step**. The registry doubles as the tool list ("render_comparison_table", "render_confirmation_dialog"…).
- Turn accessibility requirements into **automated checks** (axe-core, Playwright accessibility assertions), not just prompt text.
- Use the component contracts from concept 2 to validate the props the agent generates for the chosen widget.

---

## End-to-end: an agent changes a button colour

How the seven concepts work together when an AI agent is asked to *"make the checkout confirm button use the new brand blue"*:

1. **Scoped context (3)**: the target is `src/checkout/…`, so the agent loads the global rules plus the checkout rules.
2. **Graph (4)**: `query_impact("color.action.primary")` shows the change also affects `ConfirmButton → CheckoutFlow`.
3. **Tokens (1)**: the agent updates the **semantic token mapping**, not raw hex values in components, and resolves the new values for light and dark themes.
4. **Contracts (2)**: any component it touches is validated against its contract.
5. **Drift check (5)**: the diff is scanned for raw colours and inline styles. The change category is a token change on a critical flow, so trust policy says `human_approval_required`.
6. **Agent UI (6)**: the user sees the understood goal, the completed steps and an approval gate: *"Publish @acme/ui-tokens 2.4.0? Affects CheckoutFlow."*
7. **Widgets + a11y (7)**: the approval is shown as an accessible `ConfirmationDialog` (focus trapped, labelled buttons, Escape cancels).

---

## Moving from demo to production

| Demo stand-in | Production replacement |
|---------------|-----------------------|
| `PRIMITIVES` / `THEMES` dicts | W3C-format token JSON + Style Dictionary / Tokens Studio pipeline |
| `COMPONENT_CONTRACTS` dict | Contracts generated from TypeScript props / Storybook / Custom Elements Manifest |
| `ALWAYS_ON_RULES` / `PATH_SCOPED_RULES` | `CLAUDE.md` / `AGENTS.md` (root + nested) and glob-scoped editor rule files |
| `GRAPH_EDGES` list | Graph built by static analysis + design-tool usage data |
| Regex drift scan | Stylelint/ESLint rules, AST-based scanners, codemods |
| `TRUST_LEVELS` dict | Branch protection, CODEOWNERS, required reviews, bot permissions |
| UI-state dict | Front-end components (plan view, progress list, approval dialog) |
| Widget registry | Generative-UI component library exposed to the model as tools |

Many teams expose the token store, component contracts and impact graph to agents through an **MCP server**, so any MCP-capable coding assistant can query "which token should I use?" or "is this a valid `Banner`?" as a tool call.

---

## How to run

**Requirements:** Python **3.10+** (the scripts use `dict | None` type hints). No third-party packages.

From the repository root:

```bash
python agentic_design_system/01_semantic_token_resolution.py
python agentic_design_system/02_component_contract_validator.py
# ...and so on for 03–07
```

Each script prints the resolved tokens, validation errors, assembled context, impact graph, drift findings, UI state or widget choice. Edit the sample data (add a theme, break a contract, add a path scope, paste your own JSX into the drift checker) and re-run to explore.

### Related folders
- [`../agentic_ai_patterns/`](../agentic_ai_patterns/): core agent patterns (ReAct, tool use, HITL, guardrails).
- [`../more_agentic_concepts/`](../more_agentic_concepts/): evaluator-optimizer loops, procedural memory, context isolation, sandboxing.
- [`../rag_pipelines/`](../rag_pipelines/): Graph RAG traversal, relevant to the component graph.
