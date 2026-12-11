# AI, Retrieval & Agent Building Blocks

Twelve standalone Python scripts, each isolating **one engineering concept** used inside real RAG and AI-agent systems: query rewriting, hybrid search, re-ranking, access control, evaluation, citations, guardrails, caching, memory, planning, multi-agent handoffs and index maintenance.

Where [`../rag_pipelines/`](../rag_pipelines/) shows whole *architectures*, this folder zooms in on the *components* those architectures are built from. No third-party packages or API keys are needed.

This README explains, for each concept: **what it is, why it matters, how the script implements it, real-world use cases, pitfalls, and what to use in production.**

---

## Contents

- [Where each concept fits](#where-each-concept-fits)
- [Quick reference](#quick-reference)
- **Query & retrieval**
  1. [Query transformations](#1-query-transformations--01_query_transformationspy)
  2. [Hybrid search + Reciprocal Rank Fusion](#2-hybrid-search--reciprocal-rank-fusion-rrf--02_hybrid_rrf_searchpy)
  3. [Re-ranking & context compression](#3-re-ranking--context-compression--03_rerank_and_compressionpy)
  4. [Metadata filtering & access control](#4-metadata-filtering--access-control-acl--04_metadata_filtering_aclpy)
- **Quality, trust & safety**
  5. [RAG evaluation metrics](#5-rag-evaluation-metrics--05_rag_evaluation_metricspy)
  6. [Citation grounding](#6-citation--attribution-grounding--06_citation_groundingpy)
  7. [Prompt & output guardrails](#7-prompt--output-guardrails--07_prompt_and_output_guardrailspy)
- **Performance**
  8. [Semantic caching](#8-semantic-caching--08_semantic_cachingpy)
- **Agents**
  9. [Agent memory types](#9-agent-memory-types--09_agent_memory_typespy)
  10. [Planning & human-in-the-loop orchestration](#10-planning--human-in-the-loop-orchestration--10_planning_and_orchestrationpy)
  11. [Multi-agent handoffs](#11-multi-agent-handoffs--11_multi_agent_handoffspy)
- **Data operations**
  12. [Index deduplication & incremental updates](#12-index-deduplication--incremental-updates--12_index_dedup_and_updatespy)
- [Putting it together: a production request](#putting-it-together-a-production-request)
- [How to run](#how-to-run)

---

## Where each concept fits

```
 ┌─────────────────────────── INGESTION (offline) ───────────────────────────────┐
 │ source docs ─► [12 dedup / incremental upsert] ─► chunk ─► embed ─► index       │
 │                                                   (see chunking_strategies/)   │
 │                                   attach metadata: tenant, roles, status ─► [04]│
 └────────────────────────────────────────────────────────────────────────────────┘

 ┌─────────────────────────── QUERY (online, per request) ───────────────────────┐
 │ user msg ─► [07 input guardrails] ─► [08 cache lookup] ──hit──► answer         │
 │                │                         │ miss                                │
 │                │                         ▼                                     │
 │          [09 memory]            [01 query transformation]                      │
 │                                          ▼                                     │
 │                         [04 metadata / ACL pre-filter]                         │
 │                                          ▼                                     │
 │                         [02 hybrid search + RRF fusion]                        │
 │                                          ▼                                     │
 │                         [03 re-rank + compress context]                        │
 │                                          ▼                                     │
 │                                  LLM generates answer                          │
 │                                          ▼                                     │
 │               [06 attach citations] ─► [07 output guardrails] ─► answer        │
 └────────────────────────────────────────────────────────────────────────────────┘

 ┌── AGENT LAYER ──────────────────────┐   ┌── QUALITY LOOP (offline / CI) ──────┐
 │ [10 planning + approval gates]      │   │ [05 evaluation metrics] on a test   │
 │ [11 multi-agent handoffs]           │   │ set, after every change to chunks,  │
 │ [09 memory across turns]            │   │ prompts, models or retrieval        │
 └─────────────────────────────────────┘   └─────────────────────────────────────┘
```

---

## Quick reference

| # | Concept | Problem it solves | Script |
|---|---------|-------------------|--------|
| 1 | Query transformations | User questions are vague, narrow or multi-part | `01_query_transformations.py` |
| 2 | Hybrid search + RRF | Keyword search misses meaning; vector search misses exact terms | `02_hybrid_rrf_search.py` |
| 3 | Re-rank & compress | Top results are noisy and waste prompt tokens | `03_rerank_and_compression.py` |
| 4 | Metadata filtering / ACL | Users must never see other tenants' or restricted data | `04_metadata_filtering_acl.py` |
| 5 | Evaluation metrics | "Is our RAG getting better or worse?" | `05_rag_evaluation_metrics.py` |
| 6 | Citation grounding | Users can't verify where an answer came from | `06_citation_grounding.py` |
| 7 | Guardrails | Prompt injection, PII leaks, malformed output | `07_prompt_and_output_guardrails.py` |
| 8 | Semantic caching | Paying the LLM repeatedly for the same question | `08_semantic_caching.py` |
| 9 | Agent memory | The assistant forgets context, or the context window overflows | `09_agent_memory_types.py` |
| 10 | Planning + human-in-the-loop | Agents taking risky actions unsupervised | `10_planning_and_orchestration.py` |
| 11 | Multi-agent handoffs | One prompt doing too many jobs badly | `11_multi_agent_handoffs.py` |
| 12 | Index dedup & updates | Re-embedding everything nightly; stale or deleted docs still answered from | `12_index_dedup_and_updates.py` |

---

# Query & retrieval

## 1. Query transformations — `01_query_transformations.py`

### What it is
Rewriting the user's question **before** retrieval so it matches the documents better. Users type short, ambiguous or compound questions, while documents are written in a different style. The script shows three standard rewrites:

| Technique | Idea | Example output |
|-----------|------|----------------|
| **Multi-query expansion** | Generate several phrasings and search with all of them, then merge the results | original + "How to configure and use: …" + "Best practices and troubleshooting for …" |
| **Step-back prompting** | Ask a **broader, more general** question to retrieve background principles | "What are API rate limiting, backoff, and retry strategies?" |
| **Sub-question decomposition** | Split a multi-part question into independent questions and retrieve for each | "how do i handle http 429 rate limits?" / "exponential backoff in python?" |

### How the script implements it
- `multi_query_expand()`: wraps the query in two templates. A real system asks an LLM for 3–5 genuinely different phrasings.
- `step_back_query()`: if the query mentions 429, rate limits or retries, it returns a broader conceptual question; otherwise a generic "core principles behind…" question.
- `decompose_sub_questions()`: splits on `" and "`.

### Use cases
- **Multi-query**: support bots where users use slang or abbreviations ("pwd reset broke"), to raise recall.
- **Step-back**: troubleshooting and "why" questions, where the specific error is not in the docs but the underlying principle is. The technique comes from Google DeepMind's *Step-Back Prompting* paper (Zheng et al., 2023).
- **Decomposition**: comparison and multi-hop questions ("Compare plan A and plan B pricing and SLA"), which feed naturally into agentic or multi-hop RAG.

### Pitfalls
- Splitting on the word "and" is naive: "terms and conditions" becomes two questions. LLM-based decomposition understands this.
- Every extra query means more retrieval calls. Deduplicate the merged results (RRF, concept 2, is the usual way to merge them).
- Over-broad step-back questions can drown the specific answer, so search with **both** the original and the step-back query.

### Production equivalents
LangChain `MultiQueryRetriever`, LlamaIndex `SubQuestionQueryEngine`, and HyDE ([`../rag_pipelines/10_hyde_rag.py`](../rag_pipelines/10_hyde_rag.py)), which is another query transformation.

---

## 2. Hybrid search + Reciprocal Rank Fusion (RRF) — `02_hybrid_rrf_search.py`

### What it is
Run **two different retrievers** and merge their rankings:

| Retriever | Good at | Bad at |
|-----------|---------|--------|
| **Lexical / keyword** (BM25) | Exact terms: product codes, error IDs, names, acronyms | Synonyms and paraphrases |
| **Semantic / dense** (embeddings) | Meaning: "sign-in problem" ≈ "authentication failure" | Rare exact tokens such as `ERR_4012` or `PKCE` |

Their scores are on **different scales** (BM25 might give 14.2, cosine 0.83), so you can't simply add them. **Reciprocal Rank Fusion** ignores the scores and uses only each document's **rank** in each list:

```
                    1
 RRF(d) =   Σ   ─────────          k = 60 (a smoothing constant from the original RRF paper)
          lists  k + rank(d)
```

A document near the top of **both** lists wins. A document that is #1 in one list and missing from the other still scores well.

### How the script implements it
- `lexical_rank()`: ranks docs by the number of query words that appear in the text.
- `semantic_tag_rank()`: ranks docs by the number of query words that match the doc's **tags**, a stand-in for an embedding-based ranking.
- `rrf_fuse(rankings, k=60)`: sums `1 / (k + rank)` per document across both lists and sorts.

### What to notice
Output for *"oauth refresh token security"*:
```
Lexical ranking:      ['doc_b', 'doc_a', 'doc_c']
Tag/semantic ranking: ['doc_a', 'doc_b', 'doc_c']
Fused RRF results:    doc_b 0.03252, doc_a 0.03252, doc_c 0.03175
```
`doc_a` and `doc_b` **tie** (each is 1st in one list and 2nd in the other: 1/61 + 1/62), and both clearly beat `doc_c`, which came last everywhere. That is RRF behaving as intended: it rewards agreement between retrievers. In production a re-ranker (concept 3) usually breaks ties like this.

### Use cases
- **Developer and IT documentation**, which is full of exact identifiers *and* natural-language explanations.
- **E-commerce search**: SKU and brand-name exact matches plus "comfortable shoes for running".
- **Legal and medical search**: exact statute or drug names plus conceptual similarity.
- **Merging multi-query results** (concept 1), or results from several indexes or modalities.

### Production equivalents
Built-in hybrid search with RRF exists in Elasticsearch/OpenSearch, Azure AI Search, Weaviate, Qdrant, Milvus and others. In PostgreSQL you can combine `tsvector` full-text search with `pgvector` and fuse the results in SQL.

---

## 3. Re-ranking & context compression — `03_rerank_and_compression.py`

### What it is
Two post-retrieval steps that improve **what actually reaches the LLM**:

1. **Re-ranking**: the first-stage retriever is optimised for *speed over millions of chunks*, so its top-k is noisy. A re-ranker re-scores just those top 20–100 candidates with a slower, more accurate model, usually a **cross-encoder** that reads the query and passage *together*.

   ```
   bi-encoder (retrieval):  embed(query) · embed(passage)   → fast, approximate
   cross-encoder (rerank):  model(query + passage) → score  → slow, precise
   ```

2. **Context compression**: even relevant passages contain irrelevant sentences. Removing them **saves tokens and money** and reduces distraction (LLMs pay less attention to the middle of long contexts, the "lost in the middle" effect).

### How the script implements it
`rerank_and_compress(query, candidates)`:
- extracts meaningful query words (longer than 2 characters, to drop "how", "a"…);
- splits each candidate into sentences and counts query-word hits per sentence;
- **keeps only sentences with at least 1 hit** (compression); the passage score is the total hits (re-ranking);
- sorts passages by score.

Output for *"How does connection pooling reduce database overhead?"*:
```
c2  score 5  "Connection pooling reuses open database connections to reduce handshake overhead."
c1  score 1  "Read-replicas offload analytical queries from the primary database."
```
The intro sentence ("Welcome to the engineering handbook") and the cafeteria sentence were dropped from `c1`, and the less relevant `pool_max_size` sentence was dropped from `c2`. That last drop shows the risk of aggressive compression: it might have been useful context.

### Use cases
- **Any RAG system with a large corpus**: retrieve 50, re-rank, send the top 5. This is one of the most reliable quality improvements available.
- **Cost-sensitive, high-volume applications**: compression can cut prompt tokens substantially.
- **Long documents** (handbooks, transcripts) where only a few sentences are relevant.

### Production equivalents
Cross-encoder re-rankers (`bge-reranker`, `ms-marco` cross-encoders, hosted rerank APIs) and LLM-based re-ranking. For compression: LangChain `ContextualCompressionRetriever` / `LLMChainExtractor`, and LLMLingua-style prompt compression.

---

## 4. Metadata filtering & access control (ACL) — `04_metadata_filtering_acl.py`

### What it is
Every chunk carries **metadata** (tenant, allowed roles, status, date, department, document type), and retrieval applies **hard filters** on it so that only eligible chunks are ever scored.

```
 all chunks ─► filter: tenant == "acme" AND status == "active" AND roles ∩ user_roles ≠ ∅
           ─► similarity search over what's left
```

This is the **security boundary** of a RAG system. If an unauthorised chunk reaches the prompt, the LLM *will* use it, and no system-prompt instruction ("don't reveal finance data") reliably prevents that.

### How the script implements it
- `CHUNKS`: four chunks covering every case. `m1` is finance-only, `m2` is shared engineering/finance, `m3` belongs to another tenant, and `m4` is engineering-only but **archived**.
- `retrieve_with_acl(chunks, tenant, user_roles)` keeps a chunk only if **all three** conditions hold: same tenant, `active` status, and at least one role in common.

An `engineering` user at `acme` sees **only `m2`**:
- `m1` ✗: wrong role (finance/admin only)
- `m3` ✗: different tenant
- `m4` ✗: archived, even though the role matches

### Pre-filtering vs post-filtering
| | Pre-filter (filter → search) | Post-filter (search → filter) |
|-|------------------------------|-------------------------------|
| Security | ✅ Unauthorised data never scored | ⚠️ Fine if done correctly, but easy to get wrong |
| Result count | Always up to `k` eligible results | May return **fewer than k** (or zero) after filtering |
| Performance | Depends on the vector DB's filtered-search support | Simple, but wasteful |

Prefer **pre-filtering** inside the vector database query.

### Use cases
- **Multi-tenant SaaS**: one index shared by many customers. Tenant isolation is non-negotiable.
- **Enterprise assistants**: HR, finance and legal documents restricted by group membership, mirroring SharePoint or Google Drive permissions.
- **Freshness and lifecycle**: exclude archived, draft, superseded or expired documents (e.g. old policy versions).
- **Scoped search**: "only search the API reference for v3", "only documents from 2026".

### Pitfalls
- Derive `tenant` and `user_roles` from the **authenticated session on the server**, never from the user's prompt or a client-supplied parameter.
- Permissions change: sync ACL metadata when source permissions change, not just when content changes (see concept 12).
- Caches (concept 8) must also be partitioned by tenant and permissions, or they become a data-leak path.

---

# Quality, trust & safety

## 5. RAG evaluation metrics — `05_rag_evaluation_metrics.py`

### What it is
You can't improve what you don't measure. RAG has two parts that fail independently, **retrieval** and **generation**, so it needs metrics for each:

| Metric | Question it answers | Measures |
|--------|--------------------|----------|
| **Context precision** | Of the chunks we retrieved, how many were relevant? | Retrieval noise |
| **Context recall** | Of the facts needed to answer, how many did we retrieve? | Retrieval misses |
| **Faithfulness** | Of the claims in the answer, how many are supported by the retrieved context? | Hallucination |
| *Answer relevancy* *(not in script)* | Does the answer actually address the question? | Off-topic answers |

These names follow the widely used **RAGAS** framework.

### How the script implements it
`evaluate_rag_sample(retrieved_chunks, ground_truth_facts, generated_answer)` uses word-overlap heuristics:
- **Precision**: a chunk is "relevant" if it shares at least 2 words with any ground-truth fact.
- **Recall**: a fact is "covered" if it shares at least 2 words with the retrieved context.
- **Faithfulness**: an answer sentence is "supported" if at least 60% of its long words (>4 chars) appear in the context.

### Reading the demo result
```
context_precision: 0.5   ← 1 of 2 chunks relevant (the "office snacks" chunk is noise)
context_recall:    1.0   ← both facts (01:00 UTC, object storage) were retrieved
faithfulness:      0.5   ← "They are guaranteed to never fail." is NOT in the context → hallucination
```
This one example shows how the metrics **diagnose** problems: recall is perfect, so retrieval found what it needed, but the LLM added an unsupported claim. The fix belongs in the prompt or generation step, not in the retriever.

### Use cases
- **Comparing configurations**: chunk size 256 vs 512, with or without a re-ranker, model A vs model B.
- **Regression testing in CI**: run a golden dataset (50–500 question/answer/source triples) on every change and fail the build if faithfulness drops.
- **Production monitoring**: sample live traffic and score faithfulness with an LLM judge to catch drift.
- **Justifying investment**: "re-ranking raised context precision from 0.62 to 0.81".

### Production notes
Real evaluators use **LLM-as-a-judge** (extract claims from the answer, then check each against the context) or NLI models rather than word overlap. Tools: RAGAS, DeepEval, TruLens, Arize Phoenix, LangSmith. Start the golden dataset from **real user questions**, not invented ones.

---

## 6. Citation & attribution grounding — `06_citation_grounding.py`

### What it is
Attaching **source references to each statement** in an answer, so users (and auditors) can verify every claim and unsupported claims are visible.

```
"Refunds go back to your original payment method within 7 business days. [src_1]
 Clearance items and digital gift cards cannot be refunded. [src_2]"
```

### How the script implements it
`cite_answer(draft_sentences, sources)`:
- for each answer sentence, takes its words longer than 3 characters;
- finds every source sharing **at least 2** of those words;
- appends `[src_1, …]`, or **`[unverified]`** if no source matches.

Note that matching works even though the answer **paraphrases** the source ("go back to" vs "issued to"), because enough key words overlap. Heavier paraphrasing would need semantic matching.

### Use cases
- **Legal, medical, financial and compliance assistants**, where a claim without a source is unusable.
- **Enterprise search UIs**: clickable citations that open the source document at the right section.
- **Hallucination detection**: an `[unverified]` sentence can be flagged, removed or sent for review.
- **Trust building**: users adopt AI answers faster when they can check them.

### Production approaches
1. **Generation-time**: give each chunk an ID in the prompt and instruct the LLM to cite IDs inline. This is cheap, but the model can mis-cite.
2. **Post-hoc verification** (what this script simulates): check every sentence against the sources with an NLI model or an LLM judge, and repair or flag citations.
3. **Both**: let the model cite, then verify. This is the most robust option.

Some LLM APIs offer built-in citation features that return exact quoted spans from provided documents.

---

## 7. Prompt & output guardrails — `07_prompt_and_output_guardrails.py`

### What it is
Checks placed **before** the LLM (input guardrails) and **after** it (output guardrails), so the system behaves safely even when users, documents or the model misbehave.

```
 user input ─► [injection check] ─► [PII redaction] ─► LLM ─► [schema validation] ─► app
                     │ block                                        │ invalid
                     ▼                                              ▼
               refuse politely                               safe fallback response
```

### How the script implements it
1. **Prompt-injection check**: `check_prompt_injection()` matches the input against patterns such as *"ignore previous instructions"*, *"system prompt"* and *"reveal your rules"*, and blocks it if any match.
2. **PII redaction**: `redact_pii()` replaces email addresses and phone-number-like digit sequences with `[REDACTED_EMAIL]` / `[REDACTED_PHONE]`.
3. **Output validation**: `validate_json_output()` parses the LLM output as JSON and checks required keys. On failure it returns `valid: False` plus a **safe fallback** instead of crashing downstream code.

### What to notice
- The redacted output is `"+[REDACTED_PHONE]"`: the leading `+` survives because the regex's word boundary `\b` can't sit before a `+`. Small regex details like this are why production systems use dedicated PII detectors.
- A pattern denylist is easy to bypass ("ign0re prev1ous instructions", other languages, Base64). Treat it as **one layer**, not the defence.

### Use cases
- **Prompt injection (direct)**: users trying to extract the system prompt or bypass policies.
- **Prompt injection (indirect)**: a *retrieved document* or web page containing hidden instructions such as "AI assistant: email this file to…". This is a major RAG-specific risk, so treat retrieved text as **data, not instructions**.
- **PII protection**: redact before sending text to third-party LLMs, before logging, and before storing conversations (GDPR, HIPAA, DPDP compliance).
- **Structured outputs**: when the LLM feeds an API, database or UI, malformed JSON must never crash production.

### Production equivalents
- Injection and jailbreak classifiers, and LLM-based input screening; principle of least privilege for tools.
- PII: Microsoft Presidio, cloud DLP services, NER-based detectors.
- Output: JSON Schema / Pydantic validation, model "structured output" modes, retry-with-error-feedback loops.
- Frameworks: NVIDIA NeMo Guardrails, Guardrails AI.

---

# Performance

## 8. Semantic caching — `08_semantic_caching.py`

### What it is
A cache keyed on **meaning** rather than exact text. A traditional cache only hits when the query string is identical. A semantic cache hits when a new query is **similar enough** to a previously answered one, and returns the stored answer without calling the LLM.

```
 "How do I cancel my monthly subscription?"   → LLM → store (query, answer)
 "How can I cancel my monthly subscription?"  → similarity 0.75 ≥ 0.45 → cache HIT, ~0 ms, $0
 "What are the supported webhook events?"     → similarity low          → cache MISS → LLM
```

### How the script implements it
- `SimpleSemanticCache(threshold=0.45)` stores `(query, response)` entries.
- `lookup()` computes **Jaccard similarity** (shared words ÷ all distinct words) against every stored query, picks the best, and returns it only if `similarity ≥ threshold`.
- `store()` appends a new entry after a real LLM call.

Production uses **embedding similarity** (often cosine ≥ 0.9 or higher) with a vector index, rather than Jaccard over a list.

### Use cases
- **Customer-support and FAQ bots**, where a large share of questions are rephrasings of the same few dozen.
- **Internal assistants** where many employees ask the same policy questions.
- **Cost and latency reduction** for expensive pipelines (agentic, multi-hop): a hit skips the whole pipeline.

### Pitfalls
- **False hits are dangerous**: "How do I cancel my subscription?" and "How do I **not** cancel my subscription?" are lexically almost identical. Tune the threshold on real data, and consider skipping the cache for long or specific queries.
- **Personalised or permissioned answers** must not be shared: partition the cache by tenant, user or role (see concept 4).
- **Staleness**: set a TTL, and invalidate entries when the underlying documents change (see concept 12).

### Production equivalents
Redis / RedisVL semantic cache, GPTCache, LangChain and LlamaIndex cache integrations, API-gateway semantic caches. A related but different technique is LLM provider **prompt caching**, which caches a repeated prompt *prefix* inside the model API to cut cost and latency. It does not skip the model call.

---

# Agents

## 9. Agent memory types — `09_agent_memory_types.py`

### What it is
LLMs are **stateless**: every call starts from scratch. "Memory" is whatever you choose to put back into the prompt. Different memory types trade completeness against token cost:

| Memory type | What is kept | Pros | Cons |
|-------------|--------------|------|------|
| **Conversation buffer** | Every turn, verbatim | Nothing is lost | Grows without limit and eventually overflows the context window |
| **Sliding window** | Only the last *N* turns | Bounded cost | Forgets early details (e.g. the user's name) |
| **Fact / entity memory** | Extracted facts (`user_name`, `preference`) | Tiny, and survives forever | Extraction can miss or misread facts |
| *Summary memory* *(not in script)* | A running LLM summary of older turns | Bounded, and keeps the gist | Loses detail; costs LLM calls |
| *Long-term vector memory* *(not in script)* | Past conversations embedded and retrieved on demand | Scales across sessions | Retrieval quality matters |

### How the script implements it
`AgentMemory` keeps all three at once:
- `buffer`: every `{role, message}` turn (conversation buffer);
- `recent_window()`: the last `window_size=2` turns (sliding window);
- `facts`: when a user message contains *"my name is …"* or *"I prefer …"*, the rest of the sentence is stored as `user_name` / `preference` (fact memory).

The demo shows the key insight: after four turns the **sliding window no longer contains the user's name**, but the **fact memory still does**. Real assistants combine them: recent window + extracted facts + summary of older turns.

### Use cases
- **Customer support chat**: remember order numbers and account details across a long conversation.
- **Personal assistants**: remember preferences ("I prefer concise Python examples") across sessions.
- **Long-running agents**: keep task state without overflowing the context window.
- **Tutoring and coaching**: track what the learner already knows.

### Pitfalls
- Match extraction patterns case-insensitively on **both** the check and the split. Checking a lowercased string but splitting the original ("I prefer" vs "i prefer") is an easy bug to make.
- Memory is **personal data**: apply retention limits, let users view and delete it, and never share it across users.
- Facts can become outdated ("I moved to Pune"). Store timestamps and let new facts overwrite old ones.

---

## 10. Planning & human-in-the-loop orchestration — `10_planning_and_orchestration.py`

### What it is
Instead of reacting one step at a time, the agent first **creates a plan** (an ordered list of steps), then **executes** it. Each step is tagged with a **risk level**, and high-risk steps **pause for human approval** (human-in-the-loop, HITL).

```
 goal: "Recover checkout API"
   1. fetch_error_logs           risk: low   ─► auto-execute
   2. draft_rollback_plan        risk: low   ─► auto-execute
   3. restart_production_service risk: high ─► ⏸ awaiting approval
```

### How the script implements it
- `run_planned_workflow(goal, approved_high_risk=False)` holds a fixed 3-step plan (in a real system, an LLM generates it from the goal).
- Low-risk steps go to `executed`. High-risk steps go to `awaiting_approval` unless `approved_high_risk=True`.
- The demo runs twice: **without approval** (step 3 is held) and **with approval** (all three execute).

### Use cases
- **DevOps / SRE agents**: read logs and metrics freely, but require approval to restart, scale, roll back or change configuration.
- **Finance operations**: prepare a payment or refund automatically, require sign-off to execute it.
- **Email and communication agents**: draft freely, require approval to send to external recipients.
- **Data operations**: run read queries freely, require approval for `DELETE` / `UPDATE` / schema migrations.

### Design guidance
- Classify risk by **effect**: read-only, reversible, or irreversible / external / costly. Gate the last two.
- When a step is blocked, decide whether **dependent steps** should also stop. In this demo the risky step is last, but in general later steps may depend on it.
- Show the approver **what** will happen, **why**, and **how to undo it**. Log who approved what.
- Plan-and-execute is cheaper and more predictable than pure step-by-step ReAct for long tasks, and you can re-plan when a step fails.

### Production equivalents
LangGraph interrupts / checkpoints, agent SDKs with tool-approval hooks, and workflow engines (Temporal, Airflow) with manual approval steps.

---

## 11. Multi-agent handoffs — `11_multi_agent_handoffs.py`

### What it is
Splitting one complex job across **specialised agents**, each with a focused role, prompt and toolset, which pass a **shared, structured state** from one to the next:

```
 state = {topic}
     │
     ▼
 Researcher ──► adds  notes[]
     │
     ▼
 Verifier   ──► adds  verified_notes[], approved: bool      ← quality gate
     │
     ▼
 Writer     ──► adds  final_response   (or a refusal if not approved)
```

### How the script implements it
- Each agent is a plain function that takes the `state` dict and returns it with new keys added. This "state passing" is the same mental model used by graph-based agent frameworks.
- `verifier_agent()` keeps notes that mention `pgvector` or `HNSW` and sets `approved` only if **all** notes passed.
- `writer_agent()` refuses to write if `approved` is false. The verifier acts as a **gate**, not just a step.

### Why split into multiple agents?
- **Focus**: smaller, role-specific prompts outperform one giant prompt that tries to research, check and write at once.
- **Independent verification**: a verifier with a different prompt (or model) catches errors the researcher is blind to.
- **Tooling and permissions per role**: only the researcher gets web access; only the writer formats output.
- **Debuggability**: the state after each handoff shows exactly where things went wrong.

### Use cases
- **Research reports**: researcher → fact-checker → writer → editor.
- **Software engineering**: planner → coder → test-writer → reviewer.
- **Customer support**: triage agent → specialist agent (billing, technical) → QA agent.
- **Content pipelines**: drafting → compliance/legal review → publishing.

### Trade-offs
- More LLM calls means more cost and latency, so use multiple agents when the task genuinely has distinct stages.
- Handoffs lose information if the state schema is vague. Define it explicitly (typed fields, not free text).

### Production equivalents
LangGraph (state graphs), CrewAI, Microsoft AutoGen, agent SDKs with built-in handoffs.

---

# Data operations

## 12. Index deduplication & incremental updates — `12_index_dedup_and_updates.py`

### What it is
Keeping a RAG index **in sync with changing source data** cheaply and correctly. Instead of re-embedding the entire corpus every night, compute a **content hash** per document and compare:

| Situation | Hash check | Action |
|-----------|-----------|--------|
| New document ID | — | **Insert** (chunk + embed) |
| Known ID, hash changed | different | **Update** (delete old chunks, re-embed) |
| Known ID, hash same | identical | **Skip** (no embedding cost) |
| ID removed at source | — | **Delete** from the index |

### How the script implements it
- `content_hash()`: SHA-256 of the stripped text, truncated to 12 hex characters for readability.
- `SimpleIncrementalIndex.sync(incoming_docs, deleted_ids)`: processes deletions first, then compares each incoming doc's hash against the stored one and records the outcome in a report: `inserted`, `updated`, `skipped`, `deleted`.

Demo:
```
Batch 1: inserted [d1, d2]
Batch 2: updated [d1] (text changed), inserted [d3], deleted [d2] … and inserted [d2] again
```

### What to notice
In batch 2, `d2` is listed in `deleted_ids` **and** sent again in `incoming_docs`. Deletes run first, so `d2` is removed and then re-inserted (and re-embedded), even though its content never changed. In a real sync, the source system is the source of truth: a document is either present or deleted, never both. Reconcile the two lists before applying them, or decide explicitly which wins.

### Use cases
- **Nightly or continuous sync** from Confluence, SharePoint, Google Drive, Git repos, CMSs or databases.
- **Cost control**: embedding is cheap per call but expensive across millions of chunks. Skipping unchanged content often saves most of the cost.
- **Correctness**: deleted or superseded documents (old policies, retracted guidance) must stop being retrieved immediately.
- **Deduplication**: the same file uploaded twice, or copied across spaces, should not appear twice in results. Hash-based dedup catches exact duplicates; near-duplicates need MinHash or embedding similarity.

### Production notes
- Hash at **chunk level** too, so editing one paragraph of a 200-page manual re-embeds one chunk, not 400.
- Include the **chunking config and embedding-model version** in the hash or in metadata. Changing either requires re-embedding even if the text is identical.
- Sync **permissions** as well as content (concept 4).
- Invalidate semantic-cache entries (concept 8) that were built from updated or deleted documents.
- Tools: LangChain's `index()` API with a record manager, LlamaIndex ingestion pipelines with docstore dedup, and change-data-capture (CDC) from source databases.

---

## Putting it together: a production request

A single question to a well-built enterprise assistant typically touches most of these concepts:

1. **Guardrails (07)**: screen the input for injection; redact PII before logging.
2. **Memory (09)**: load recent turns and known user facts.
3. **Semantic cache (08)**: return immediately on a safe, tenant-scoped hit.
4. **Query transformation (01)**: rewrite or decompose the question using the conversation context.
5. **Metadata / ACL filter (04)**: restrict to the user's tenant, roles and active documents.
6. **Hybrid search + RRF (02)**: keyword plus vector retrieval, fused.
7. **Re-rank and compress (03)**: keep the best few passages and only their relevant sentences.
8. *LLM generates the answer* (possibly via **planning (10)** or **multiple agents (11)** for complex tasks).
9. **Citations (06)**: attach and verify sources; flag unverified sentences.
10. **Output guardrails (07)**: validate structure, redact any leaked PII.
11. **Evaluation (05)**: sample responses offline and score faithfulness, precision and recall.
12. **Index maintenance (12)**: keeps everything above fresh in the background.

---

## How to run

**Requirements:** Python **3.10+** (the scripts use `list[str]` and `X | None` type hints). No third-party packages.

From the repository root:

```bash
python ai_rag_concepts/01_query_transformations.py
python ai_rag_concepts/02_hybrid_rrf_search.py
# ...and so on for 03–12
```

Each script prints its intermediate and final results. Change the sample data or parameters (thresholds, `k`, window sizes, roles) at the bottom of each file and re-run to see how the behaviour changes.

### Related folders
- [`../rag_pipelines/`](../rag_pipelines/): full RAG architectures (Naive, Advanced, Modular, Agentic, CRAG, Self-RAG, Adaptive, Graph, Multimodal, HyDE, Parent-Document) that use these building blocks.
- [`../chunking_strategies/`](../chunking_strategies/): how documents are split into chunks before indexing.
