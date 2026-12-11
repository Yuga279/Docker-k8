# RAG Pipeline Patterns

Eleven standalone Python scripts. Each one shows a single **Retrieval-Augmented Generation (RAG)** architecture from start to finish.
They use small in-memory datasets and mock "LLM" functions, so you can run them with no API keys, no vector database and no `pip install`, and read every step in a few dozen lines.

This README explains **what each pattern is, why it exists, how the script implements it, where it is used in real systems, and what to watch out for**.

---

## Contents

- [What RAG is, in one minute](#what-rag-is-in-one-minute)
- [Quick reference](#quick-reference)
- [How the patterns relate](#how-the-patterns-relate)
- Patterns
  1. [Naive RAG](#1-naive-rag--01_naive_ragpy)
  2. [Advanced RAG](#2-advanced-rag--02_advanced_ragpy)
  3. [Modular RAG](#3-modular-rag--03_modular_ragpy)
  4. [Agentic RAG](#4-agentic-rag--04_agentic_ragpy)
  5. [Corrective RAG (CRAG)](#5-corrective-rag-crag--05_corrective_ragpy)
  6. [Self-RAG](#6-self-rag--06_self_ragpy)
  7. [Adaptive RAG](#7-adaptive-rag--07_adaptive_ragpy)
  8. [Graph RAG](#8-graph-rag--08_graph_ragpy)
  9. [Multimodal RAG](#9-multimodal-rag--09_multimodal_ragpy)
  10. [HyDE RAG](#10-hyde-rag--10_hyde_ragpy)
  11. [Parent-Document RAG](#11-parent-document-small-to-big-rag--11_parent_document_ragpy)
- [Choosing a pattern](#choosing-a-pattern)
- [Moving from demo to production](#moving-from-demo-to-production)
- [How to run](#how-to-run)

---

## What RAG is, in one minute

A large language model (LLM) only knows what was in its training data. It does not know your refund policy, last quarter's metrics or the runbook your team wrote yesterday. **RAG** fixes this at question time:

```
             ┌──────────── INDEXING (offline, once per document change) ────────────┐
 documents → │ split into chunks → turn each chunk into a vector → store in an index │
             └───────────────────────────────────────────────────────────────────────┘

             ┌──────────── QUERYING (online, once per question) ─────────────────────┐
 question  → │ find the most similar chunks → put them in the prompt → LLM answers   │
             └───────────────────────────────────────────────────────────────────────┘
```

The LLM is told to answer **using the retrieved text**, so the answer is grounded in your data, can be updated without retraining, and can cite its sources.

Every pattern in this folder keeps that core idea and changes one part of it: *how the query is prepared*, *where and how retrieval happens*, *whether retrieval happens at all*, or *how the result is checked*.

---

## Quick reference

| # | Pattern | Core idea in one line | Reach for it when… | Script |
|---|---------|----------------------|--------------------|--------|
| 1 | Naive RAG | Chunk → retrieve top-k → stuff into prompt | You need a working baseline fast | `01_naive_rag.py` |
| 2 | Advanced RAG | Improve the query before and the results after retrieval | Users phrase things differently from your docs | `02_advanced_rag.py` |
| 3 | Modular RAG | Swappable components plus a router that picks a source | Knowledge lives in several different stores | `03_modular_rag.py` |
| 4 | Agentic RAG | An LLM loop decides which tool to call next | Answers need several lookups and/or calculation | `04_agentic_rag.py` |
| 5 | Corrective RAG | Grade what was retrieved; fall back if it is poor | Your knowledge base has coverage gaps | `05_corrective_rag.py` |
| 6 | Self-RAG | The model reflects: retrieve? relevant? supported? | Hallucinations are costly | `06_self_rag.py` |
| 7 | Adaptive RAG | Classify query difficulty, then pick the cheapest strategy that works | Mixed traffic, cost and latency matter | `07_adaptive_rag.py` |
| 8 | Graph RAG | Retrieve by walking entity relationships | Questions are about *how things connect* | `08_graph_rag.py` |
| 9 | Multimodal RAG | One index over text, tables and images | Answers are hidden in tables and diagrams | `09_multimodal_rag.py` |
| 10 | HyDE | Search with a *hypothetical answer* rather than the question | Short or vague questions miss the right docs | `10_hyde_rag.py` |
| 11 | Parent-Document | Match small chunks, return their big parent | You need precise matching **and** full context | `11_parent_document_rag.py` |

---

## How the patterns relate

These are not eleven competing products. Most production systems **combine** several of them.

```
                         Naive RAG  (01)  ── the baseline everything builds on
                              │
     ┌────────────────────────┼─────────────────────────────┐
     │                        │                             │
 improve the steps      restructure the pipeline     add judgement / control
     │                        │                             │
 Advanced RAG (02)      Modular RAG (03)             Corrective RAG (05)
 HyDE (10)              Graph RAG (08)               Self-RAG (06)
 Parent-Document (11)   Multimodal RAG (09)          Adaptive RAG (07)
                                                     Agentic RAG (04)
```

- **Better retrieval quality**: Advanced (query expansion, re-ranking), HyDE (better query vector), Parent-Document (better context window).
- **Different kinds of knowledge**: Modular (many stores), Graph (relationships), Multimodal (tables and images).
- **Decision making**: Adaptive decides *how much* to retrieve. Self-RAG decides *whether* to retrieve and checks the result. CRAG decides *whether retrieval succeeded*. Agentic lets the model decide *everything step by step*.

A typical enterprise assistant might be: **Adaptive** router → **Advanced** hybrid retrieval with **Parent-Document** chunks → **CRAG** grading with web fallback → **Self-RAG**-style support check before answering.

---

## 1. Naive RAG — `01_naive_rag.py`

### What it is
The original "retrieve-then-read" recipe, and the baseline every other pattern is measured against. It has three fixed stages and no feedback loops:

1. **Index**: split each document into chunks and turn each chunk into a vector.
2. **Retrieve**: turn the question into a vector and take the `top_k` most similar chunks.
3. **Generate**: paste those chunks into the prompt and let the LLM answer.

### How the script implements it
| Step | Function | What it does |
|------|----------|--------------|
| Chunking | `chunk_text()` | Fixed windows of 12 words with a 3-word overlap (step = 9 words) |
| "Embedding" | `tokenize()` + `Counter` | Each chunk becomes a bag-of-words count vector, standing in for a real embedding |
| Similarity | `cosine_sim()` | Cosine similarity between the query vector and each chunk vector |
| Retrieval | `NaiveRAG.retrieve()` | Scores every chunk, sorts, returns `top_k=2` with the score attached |
| Generation | `NaiveRAG.generate()` | Mock LLM: echoes the question and joined context. Swap this for a real LLM call |

> The docstring says "TF-IDF", but the vectors are raw term counts with no IDF weighting. Common words such as "the" therefore count as much as rare, meaningful words.

### Use cases
- **Internal FAQ / help-centre bot** over a few hundred clean, well-written articles.
- **Proof of concept**, to show stakeholders that "chat with our docs" works before investing more.
- **Small, homogeneous corpora** where questions use the same words as the documents, such as product manuals.

### Limitations, and why the other patterns exist
- **Vocabulary mismatch.** Run the script: the query says "refund" but the document says "Refunds". With no stemming or embeddings, the cosine score is **0.0**. The right chunk comes back only because every chunk scored zero and it happened to be first. Real embeddings fix most of this, and pattern 2 adds query expansion.
- **No quality control.** If retrieval returns junk, the LLM still answers from it. Patterns 5 and 6 address this.
- **Chunk boundary damage.** Fixed windows split sentences ("...after the returned" / "after the returned item is inspected"). See `chunking_strategies/` and pattern 11.
- **Always retrieves.** Even "hello" triggers a search. Patterns 6 and 7 address this.

### Try it
```bash
python rag_pipelines/01_naive_rag.py
```
Change the query to `"How long do refunds take?"` (matching the document's plural) and watch the score jump from 0.0. That one experiment shows why semantic embeddings matter.

---

## 2. Advanced RAG — `02_advanced_rag.py`

### What it is
Naive RAG plus optimisations **before** and **after** retrieval. The term comes from the RAG survey literature (Gao et al., 2023), which groups improvements into three stages:

```
 Pre-retrieval                  Retrieval                    Post-retrieval
 ─────────────                  ─────────                    ──────────────
 query rewriting / expansion →  hybrid search (keyword   →   re-ranking,
                                + semantic)                  context compression
```

### How the script implements it
1. **Query expansion**: `expand_query()` looks up each query word in a `SYNONYMS` table (`password → passcode, login, credentials`, `reset → change, recover, forgot`). It returns the original query plus one expanded query.
2. **Hybrid retrieval**: `hybrid_retrieve()` scores each document against *every* query variant using
   - **term overlap** (a lexical signal, like BM25), plus
   - a **phrase bonus** of +1.5 if any long word (>4 chars) from the query appears inside the document text (a rough stand-in for a semantic signal).

   A document keeps its **best** score across variants (`max(prev, score)`), and the top 3 go forward.
3. **Re-ranking**: `rerank()` simulates a cross-encoder. It re-scores each candidate against the **original** query using `0.5 × initial_score + 3.0 × coverage`, where coverage is the fraction of query words found in the document.

Expected result: the password-reset document jumps to the top (`rerank_score ≈ 5.4`) and the others drop below 1.

### Use cases
- **Customer support search**: users write "I'm locked out" while the article says "reset credentials".
- **Enterprise search with jargon and IDs**: hybrid search catches exact tokens such as `ERR_4012` or `SKU-88A` that embeddings often blur.
- **Large corpora**, where the first-stage retriever must be cheap and broad and the re-ranker precise and small.

### Trade-offs
- Each stage adds latency (a re-ranker over 50 candidates typically adds tens to hundreds of milliseconds).
- Synonym lists drift out of date. Production systems usually let an LLM generate query variants instead (see `ai_rag_concepts/01_query_transformations.py`).
- Re-ranking against the **original** query, not the expanded one, is deliberate: expansion adds recall, and re-ranking restores precision.

### Production equivalents
BM25 + dense vectors fused with Reciprocal Rank Fusion (`ai_rag_concepts/02_hybrid_rrf_search.py`), and a cross-encoder re-ranker such as `bge-reranker` or a hosted rerank API (`ai_rag_concepts/03_rerank_and_compression.py`).

---

## 3. Modular RAG — `03_modular_rag.py`

### What it is
An architecture style, not a single algorithm. The pipeline is built from **interchangeable modules** (retrievers, routers, re-rankers, generators) that share a common interface, so you can add, remove or replace one without rewriting the others. The key new module is a **router** that sends each query to the source most likely to answer it.

```
                 ┌──► PolicyRetriever     (refunds, shipping, returns)
 query ─► router ├──► MetricsRetriever    (latency, uptime, growth)
                 └──► FallbackWebRetriever (anything else)
```

### How the script implements it
- Each retriever class exposes the same tiny interface: a `name` attribute and a `search(query) -> list[str]` method. This is duck typing, so any object with those two members can be plugged in.
- `ModularRAG.route()` inspects the query for keywords (`latency`, `q3`… → metrics; `return`, `refund`… → policy; otherwise → fallback).
- `ask()` reports **which module was chosen** (`routed_to`), which is invaluable when debugging a real system.

The three demo queries each land in a different module.

### Use cases
- **Organisations with separate knowledge silos**: HR policies in SharePoint, KPIs in a SQL warehouse, engineering docs in Confluence. Each gets its own retriever.
- **Mixing retrieval types**: route numeric questions to a text-to-SQL module and narrative questions to vector search.
- **Vendor flexibility**: swap a vector database or embedding model behind the same interface without touching the rest.
- **A/B testing**: route a percentage of traffic to a new retriever and compare.

### Trade-offs
- Keyword routing is brittle: "What did refunds do to Q3 growth?" matches both lists, and the first `if` wins. Production routers use an LLM classifier or embedding similarity to route descriptions, and can also send a query to *several* modules and merge the results.
- More modules means more things to monitor. Log the routing decision with every request.

### Production equivalents
LlamaIndex `RouterQueryEngine`, LangChain/LangGraph conditional edges, semantic routers based on embedding similarity.

---

## 4. Agentic RAG — `04_agentic_rag.py`

### What it is
Retrieval becomes one **tool** among several, and an **agent** (an LLM in a loop) decides what to do at each step. This usually follows the *ReAct* pattern:

```
 ┌─► Thought:      "I need the Starter price and the annual discount."
 │   Action:       search_docs("Starter plan annual billing")
 │   Observation:  "Starter plan costs $29 ... Annual billing gives a 20% discount"
 │   Thought:      "Now I can calculate."
 │   Action:       calculate_annual_cost(29, 12, 20)
 │   Observation:  "$3340.80/year"
 └── Thought:      "I have enough → final answer"     (or loop again, up to max_steps)
```

### How the script implements it
- **Tools**: `search_docs()` (retrieval) and `calculate_annual_cost()` (computation). LLMs are unreliable at arithmetic, so delegating it to a tool is a core agentic idea.
- **Agent loop**: `SimpleAgenticRAG.run()` iterates up to `max_steps=4`. At each step it checks what it has already learned (`collected_facts`) and picks the next action. The decision logic here is hard-coded `if` statements; in a real system an LLM makes this choice.
- **Trace**: every step records `tool`, `input` and `observation`. Tracing is essential for debugging agents.

Output: two steps (search, then calculate) ending in *12 seats at $23.20/mo = $3,340.80/year*.

### Use cases
- **Questions that need retrieval plus reasoning or computation**: pricing quotes, loan calculations, capacity planning.
- **Multi-source research**: "Compare our SLA with the competitor's public SLA" means searching internal docs, then the web, then comparing.
- **Operational assistants**: "Why did the checkout service fail last night?" means search logs, then look up the runbook, then query metrics.
- **Ticket triage**: look up the customer, their plan and similar past tickets, then draft a reply.

### Trade-offs
- **Cost and latency**: every loop iteration is an LLM call.
- **Non-determinism**: the same question can take different paths. Use evaluation sets and tracing.
- **Runaway loops**: always cap steps (`max_steps`), as this script does.
- **Safety**: tools that *change* things (send email, restart a service) need approval gates. See `ai_rag_concepts/10_planning_and_orchestration.py`.

---

## 5. Corrective RAG (CRAG) — `05_corrective_rag.py`

### What it is
From *Corrective Retrieval Augmented Generation* (Yan et al., 2024). A lightweight **retrieval evaluator** grades the retrieved documents **before** generation and takes a corrective action based on the grade:

| Grade | Meaning | Action |
|-------|---------|--------|
| `CORRECT` | Local docs clearly answer the question | Use local docs |
| `AMBIGUOUS` | Partially relevant | Use local docs **plus** an external search |
| `INCORRECT` | Local docs are off-topic or missing | Discard them, use external search |

The insight: in Naive RAG, a bad retrieval silently becomes a bad answer. CRAG makes the failure **visible and recoverable**.

### How the script implements it
- `retrieve_local()`: keyword-overlap search over `LOCAL_DOCS` (two Python facts).
- `grade_relevance()`: computes the best *fraction of query words found in a doc*. **≥ 0.35 → CORRECT, ≥ 0.15 → AMBIGUOUS, else INCORRECT.**
- `fallback_web_search()`: looks the query up in `MOCK_WEB_RESULTS`, standing in for a real web or search API.
- `ask()`: returns the grade and `source_used`, so you can see which branch ran.

Demo results:
- *"Tell me about SQLite in Python"* → `CORRECT` → local KB only.
- *"How do I handle Asia/Kolkata timezone in Python?"* → `AMBIGUOUS` (only "in" and "python" overlap, 2 of 9 query words ≈ 0.22) → local plus web, and the web result supplies the real answer (`zoneinfo.ZoneInfo`).

### Use cases
- **Knowledge bases with gaps**: internal docs cover your product but not general how-to questions.
- **Fast-moving domains** (security advisories, pricing, regulations), where local data goes stale and live search fills the gap.
- **Reducing confident wrong answers**: an `INCORRECT` grade can also route to "I don't know" instead of the web.

### What to notice and improve
- In the `AMBIGUOUS` case the two irrelevant local docs are still passed to the generator. The CRAG paper also **refines** documents, keeping only relevant "knowledge strips". Combine this with `ai_rag_concepts/03_rerank_and_compression.py`.
- Production graders are usually a small LLM or a fine-tuned classifier asked "Is this document relevant to the question? yes/no", not word overlap.
- Thresholds (0.35 / 0.15) must be tuned on your own data with an evaluation set (`ai_rag_concepts/05_rag_evaluation_metrics.py`).

---

## 6. Self-RAG — `06_self_rag.py`

### What it is
From *Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection* (Asai et al., 2023). The model is trained to emit special **reflection tokens** that control its own pipeline:

| Reflection | Question the model asks itself |
|-----------|--------------------------------|
| `[Retrieve]` | Do I even need to look anything up? |
| `[IsRel]` | Is this retrieved passage relevant? |
| `[IsSup]` | Is my answer actually supported by the passages? |
| `[IsUse]` | Is the answer useful overall? *(not in this demo)* |

The difference from CRAG: CRAG grades **retrieval**, while Self-RAG critiques **both retrieval and its own generated answer**, and can skip retrieval entirely.

### How the script implements it
1. `needs_retrieval()` → **[Retrieve]**: greetings ("hi", "thanks") and queries of two words or fewer skip retrieval.
2. `retrieve_and_filter()` → **[IsRel]**: keeps passages sharing at least one word with the query.
3. `draft_answer()`: builds an answer from the evidence, or says it doesn't know.
4. `is_supported()` → **[IsSup]**: at least 70% of the answer's long words (>4 chars) must appear in the evidence, otherwise the answer is replaced by a refusal.

Demo: `"Hello"` → `NO_RETRIEVAL`. The PostgreSQL question → `RETRIEVE`, two passages, `supported=True`.

### Use cases
- **Chat assistants with mixed traffic**: small talk shouldn't cost a vector search.
- **High-stakes answers** (medical, legal, finance, compliance), where an unsupported answer is worse than "I don't know".
- **Long-form generation**: in the paper, the model retrieves again **per segment** of a long answer as needed.

### What to notice
- The `[IsRel]` filter is loose: the *vacuuming* passage passes because it shares the word "postgresql". Raise the threshold or use a semantic relevance check.
- Here the draft *is* the evidence concatenated, so `[IsSup]` will always pass. With a real LLM the draft can drift from the evidence, which is exactly what `[IsSup]` exists to catch. Production systems often use an NLI (entailment) model or an LLM-as-judge for this check.

---

## 7. Adaptive RAG — `07_adaptive_rag.py`

### What it is
From *Adaptive-RAG* (Jeong et al., 2024). A **query-complexity classifier** runs first and picks the cheapest strategy likely to succeed:

| Class | Example | Strategy | Cost |
|-------|---------|----------|------|
| `direct` | "What is RAG?" | Answer from the model's own knowledge, no retrieval | lowest |
| `single_hop` | "Which version launched Project Apollo?" | One retrieval, one fact | medium |
| `multi_hop` | "Which cluster runs Apollo **and** what is its escalation time?" | Chain several facts or retrieval rounds | highest |

The insight: treating every query as hard wastes money and time, and treating every query as easy fails the hard ones.

### How the script implements it
- `classify_complexity()` uses keyword rules: definitional words → `direct`; conjunctions or relationship words ("and", "which cluster", "escalation") → `multi_hop`; otherwise `single_hop`.
- `ask()` branches:
  - `direct` returns a canned answer, as if the LLM answered alone.
  - `single_hop` returns one fact.
  - `multi_hop` chains all three facts: *Apollo → runs on prod-us-east → 15-minute escalation*.

### Use cases
- **High-volume assistants** where most questions are simple and a few are complex: cut average latency and cost while keeping quality on hard questions.
- **Tiered model usage**: route `direct` to a small, cheap model and `multi_hop` to a larger reasoning model or an agentic pipeline (pattern 4).
- **SLA-sensitive products** that must answer most questions in under a second.

### Production notes
- The classifier is usually a small fine-tuned model or a cheap LLM call that returns a label. In the paper, labels are learned from which strategy actually succeeded on training questions.
- Keyword rules need care with **substring matching**: checking `"hi" in query` also matches "w**hi**ch" and "t**hi**s". Match whole words (for example `re.search(r"\bhi\b", q)`) or use a real classifier.

---

## 8. Graph RAG — `08_graph_rag.py`

### What it is
Knowledge is stored as a **graph of entities and relationships** (triples: *subject –RELATION→ object*) instead of, or alongside, text chunks. Retrieval **walks the graph** from the entities in the question, collecting connected facts.

Vector search finds text that *looks similar* to the question. Graph search finds facts that are *connected* to it, even when they share no words with the question.

```
 Alice ─LEADS→ Search Team ─OWNS→ Vector Index Service ─DEPENDS_ON→ pgvector ←MAINTAINS─ Bob
  hop 1               hop 2                         hop 3                       hop 4
```

### How the script implements it
- `TRIPLES`: four relationships forming the chain above.
- `find_connected(seed_entity, hops)`: breadth-first expansion. On each hop it collects every triple whose subject **or** object has already been visited, then adds both ends to the visited set.
- `ask()` formats the collected edges as readable paths (`Alice -[LEADS]-> Search Team`).

### What to notice: hop depth matters
The demo question is *"What database does Alice's team's service depend on, and who maintains it?"*. Answering it needs the whole chain, which is **4 hops** from Alice, but `ask()` uses `hops=2`:

| `hops` | Edges found |
|--------|-------------|
| 1 | Alice → Search Team |
| 2 | … → Vector Index Service |
| 3 | … → pgvector *(database found)* |
| 4 | … ← Bob *(maintainer found)* |

Too few hops misses the answer, and too many pulls in large parts of the graph. Real systems pick hop depth from the question, or let an agent expand step by step.

### Use cases
- **Org and ownership questions**: "Who owns the service that our failing job depends on?"
- **Impact analysis**: "Which customers are affected if library X has a vulnerability?" (service → dependency → deployment → customer).
- **Fraud and compliance**: following transactions across accounts and entities.
- **Research and biomedical**: drug → target protein → disease relationships.
- **"Global" questions over a corpus**: Microsoft's GraphRAG builds a graph from documents, clusters it into communities and pre-summarises them, so it can answer "What are the main themes across all these reports?", which chunk retrieval handles poorly.

### Production notes
- Triples are typically **extracted by an LLM** from documents, then stored in a graph database such as Neo4j and queried with Cypher or Gremlin.
- Entity resolution ("Bob", "Robert Smith", "@bsmith" are the same person) is the hardest part.
- Hybrid is common: vector search finds the seed entities, and graph traversal expands from them.

---

## 9. Multimodal RAG — `09_multimodal_rag.py`

### What it is
Retrieval over content that is **not plain prose**: tables, images, diagrams, charts, sometimes audio and video. There are two main strategies:

1. **Convert everything to text**: caption images with a vision model, serialise tables to text or Markdown, transcribe audio. Then use a normal text index. *(This is what the demo simulates.)*
2. **Native multimodal embeddings**: models such as CLIP embed images and text into the same vector space, so a text query can retrieve an image directly.

Each item keeps a **`modality` tag**, so the generator knows whether it is reading a table or a figure caption, and the UI can show the original image or table.

### How the script implements it
- `MULTIMODAL_ITEMS`: one text passage, one serialised table (temperature vs charge speed), one image caption (thermal-sensor diagram).
- `retrieve()`: word-overlap scoring across **all modalities in one list**, `top_k=2`.
- `ask()`: labels each retrieved piece with its modality (`[table]`, `[image_caption]`).

### What to notice
The query asks for *"the fast charge rate at 25C"*, and the answer (`25C: 1.5C fast charge`) is **in the table**. But the table scores 3 while the prose passage scores 4, partly by matching filler words such as "the" and "at". So the table is **not retrieved**. This is the classic multimodal RAG problem: serialised tables and captions are terse and lose to wordy prose in similarity search. Common fixes:
- Generate a **natural-language summary** of each table ("At 25°C the pack supports 1.5C fast charging…") and index the summary while returning the raw table.
- Remove stop words / use embeddings instead of raw overlap.
- Retrieve top-k **per modality**, then merge.

### Use cases
- **Technical manuals and datasheets**: wiring diagrams, spec tables.
- **Financial reports**: most of the numbers live in tables.
- **Healthcare**: radiology images plus reports.
- **E-commerce**: "show me a red dress like this photo".
- **Slide decks and scanned PDFs**, where key content is in charts and screenshots.

---

## 10. HyDE RAG — `10_hyde_rag.py`

### What it is
**Hypothetical Document Embeddings**, from *Precise Zero-Shot Dense Retrieval without Relevance Labels* (Gao et al., 2022).

Questions and answers look different: "How do I recover from a broken release?" shares few words with "run `kubectl rollout undo deployment/<name>`". HyDE therefore:

1. asks an LLM to **write a plausible answer** to the question (it may contain wrong details, which is fine),
2. embeds **that hypothetical answer**, and
3. searches for real documents similar to it.

Answer-to-answer similarity is usually stronger than question-to-answer similarity. The fake document is only used as a search key and is **never shown to the user**.

### How the script implements it
- `generate_hypothetical_doc()`: a mock LLM. Queries containing "rollback", "undo" or "bad release" get a realistic hypothetical passage ("revert a bad deployment release, run a rollout undo command…"). Anything else gets a generic template.
- `ask()`: scores each corpus document by word overlap with the **hypothetical doc**, not the query, and returns the best one.

### What to notice
The demo query says "**broken** deployment release", which doesn't hit the trigger words, so the *generic* template is used. It still finds the right document through the shared word "deployment". Add `"broken"` to the trigger list and compare the `best_match_score`. You'll see why a good hypothetical answer improves retrieval.

### Use cases
- **Short or vague queries**: "rollback?", "slow login".
- **Zero-shot domains** with no labelled query/document pairs for training a retriever.
- **Cross-style retrieval**: casual user questions against formal documentation or academic papers.

### Trade-offs
- Adds one LLM call **before** retrieval, which adds latency.
- If the LLM knows nothing about the topic (very private or very new information), the hypothetical answer can point retrieval in the wrong direction. Searching with both the query and the HyDE document, then fusing the results, is a common safeguard.

---

## 11. Parent-Document (Small-to-Big) RAG — `11_parent_document_rag.py`

### What it is
This pattern resolves the main chunk-size tension:

| Small chunks | Large chunks |
|--------------|--------------|
| ✅ Precise matching: the embedding represents one idea | ✅ Full context for the LLM to answer well |
| ❌ Too little context to answer from | ❌ Diluted embeddings, so matching is fuzzy |

Small-to-big gets both: **index small child chunks for matching, but return the larger parent section to the LLM**.

```
 Parent: "Data Retention & Deletion" (full section)
   ├── child: "Audit logs are retained for 365 days in"
   ├── child: "hot storage and archived for 7 years. When"
   ├── child: "a workspace is deleted, customer data is purged"   ◄── best match
   └── ...
                     ⇒ return the WHOLE parent section to the LLM
```

### How the script implements it
- `__init__`: splits every parent section into 8-word **child chunks**, each remembering its `parent_id`.
- `ask()`: finds the child with the most query-word overlap, looks up its parent in `parent_map`, and returns the **full parent text** as context.

Demo: the child *"a workspace is deleted, customer data is purged"* matches, and the LLM receives the whole retention section, including the "14 days" detail and the related backup-expiry rule.

### Use cases
- **Contracts and policies**: the match is one clause, but interpreting it needs neighbouring clauses and exceptions.
- **Technical documentation**: the match is one step, but the reader needs the whole procedure.
- **Support knowledge bases**: match the symptom sentence, return the full troubleshooting article.
- **Research papers**: match a sentence, return the full paragraph or section.

### Production notes
- If several children of the **same parent** match, deduplicate so the parent is sent only once.
- Parents can be very large. Cap their size, or use a middle layer (child → paragraph → section).
- Ready-made: LangChain `ParentDocumentRetriever`, LlamaIndex `AutoMergingRetriever`. See also `chunking_strategies/07_hierarchical_chunking.py` for how the parent/child index is built.

---

## Choosing a pattern

| Situation | Start with | Add later |
|-----------|-----------|-----------|
| First prototype, clean docs | Naive (01) | Advanced (02) |
| Users' wording differs from the docs | Advanced (02) | HyDE (10) |
| Answers need surrounding context | Parent-Document (11) | Re-ranking (02) |
| Several separate knowledge stores | Modular (03) | Adaptive (07) |
| Questions about relationships and ownership | Graph (08) | Agentic (04) |
| Key facts live in tables and diagrams | Multimodal (09) | Parent-Document (11) |
| KB has gaps, or topics change quickly | Corrective (05) | Self-RAG (06) |
| Wrong answers are expensive | Self-RAG (06) | Citation grounding (`ai_rag_concepts/06`) |
| Mixed easy/hard traffic, cost-sensitive | Adaptive (07) | Agentic (04) for the hard tier |
| Needs calculation or multiple tools | Agentic (04) | Planning + approval (`ai_rag_concepts/10`) |

**Rule of thumb:** start with the simplest pattern, build an evaluation set (`ai_rag_concepts/05_rag_evaluation_metrics.py`), and add complexity only when the metrics show a specific failure it fixes.

---

## Moving from demo to production

Each script uses a stand-in. Here is what to replace it with:

| Demo stand-in | Production replacement |
|---------------|-----------------------|
| `Counter` word vectors, word overlap | Embedding model (hosted embedding API or open-source models such as `bge`, `e5`, `gte`) |
| Python lists | Vector database: pgvector, Qdrant, Weaviate, Pinecone, Milvus, Elasticsearch/OpenSearch |
| `generate()` / mock answer strings | An LLM API call with a prompt such as *"Answer using only the context below. If the answer is not in the context, say so."* |
| Keyword routers and graders | A small LLM classifier, or a fine-tuned model |
| `SYNONYMS` dict | LLM query rewriting |
| `TRIPLES` list | LLM-extracted knowledge graph in Neo4j or similar |
| `MOCK_WEB_RESULTS` | A web search API |

Orchestration frameworks that implement most of these patterns: **LangChain / LangGraph**, **LlamaIndex**, **Haystack**.

---

## How to run

**Requirements:** Python **3.10+** (the scripts use `list[str]` and `X | None` type hints and `dict | dict` merging). No third-party packages.

From the repository root:

```bash
python rag_pipelines/01_naive_rag.py
python rag_pipelines/02_advanced_rag.py
# ...and so on for 03–11
```

Each script prints its intermediate steps (retrieved chunks, scores, routing decisions, grades, traces) as well as the final answer. Reading that output alongside the code is the fastest way to learn each pattern.

### Related folders
- [`../chunking_strategies/`](../chunking_strategies/): how documents are split before indexing (the "chunk" step of every pattern above).
- [`../ai_rag_concepts/`](../ai_rag_concepts/): the building blocks used inside these pipelines (query rewriting, hybrid search, re-ranking, ACL filtering, evaluation, guardrails, caching, agents).
