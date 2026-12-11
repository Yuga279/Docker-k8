# Chunking Strategies for RAG

Eight standalone Python scripts, each showing one way to **split documents into chunks** before they are embedded and indexed for retrieval. They use no third-party packages, so you can run any of them immediately and compare outputs side by side.

This README explains **what each strategy is, how the script implements it, when to use it, and what it costs you**, plus how to choose and tune a strategy for a real system.

---

## Contents

- [Why chunking matters](#why-chunking-matters)
- [Key vocabulary](#key-vocabulary)
- [Quick reference](#quick-reference)
- Strategies
  1. [Fixed-size chunking](#1-fixed-size-chunking--01_fixed_size_chunkingpy)
  2. [Recursive chunking](#2-recursive-chunking--02_recursive_chunkingpy)
  3. [Sentence chunking](#3-sentence-chunking--03_sentence_chunkingpy)
  4. [Semantic chunking](#4-semantic-chunking--04_semantic_chunkingpy)
  5. [Markdown / structural chunking](#5-markdown--structural-chunking--05_markdown_structural_chunkingpy)
  6. [Sliding-window chunking](#6-sliding-window-chunking--06_sliding_window_chunkingpy)
  7. [Hierarchical (parent-child) chunking](#7-hierarchical-parent-child-chunking--07_hierarchical_chunkingpy)
  8. [Agentic / proposition chunking](#8-agentic--proposition-chunking--08_agentic_proposition_chunkingpy)
- [Side-by-side comparison](#side-by-side-comparison)
- [Choosing a strategy](#choosing-a-strategy)
- [Tuning tips that apply to every strategy](#tuning-tips-that-apply-to-every-strategy)
- [How to run](#how-to-run)

---

## Why chunking matters

In a RAG system, the **chunk is the unit of retrieval**: it is what gets embedded, what the search ranks, and what gets pasted into the LLM's prompt. Chunking is therefore one of the highest-impact and most underrated decisions in the pipeline.

```
 document ──► [ CHUNKING ] ──► chunks ──► embed ──► vector index ──► retrieve ──► LLM
                  ▲
                  └── decides what a "searchable fact" looks like
```

There are three reasons we chunk at all:
1. **Model limits.** Embedding models accept a limited input length, and longer inputs blur into a single average meaning.
2. **Precision.** A chunk about one topic produces an embedding that clearly represents that topic, so it matches the right questions.
3. **Prompt budget.** You can only fit a few thousand tokens of context into the LLM. Smaller relevant pieces beat one huge document.

The central trade-off:

| Chunks too **small** | Chunks too **large** |
|----------------------|----------------------|
| Missing context ("it costs $29" — *what* costs $29?) | Embedding is diluted by several topics, so matching is fuzzy |
| More chunks to store and search | Fewer chunks fit into the prompt |
| Facts split across boundaries | Irrelevant text sent to the LLM (cost, distraction) |

Every strategy below is a different answer to **"where should the boundaries go?"**

---

## Key vocabulary

| Term | Meaning |
|------|---------|
| **Chunk size** | How big each piece is, in characters, words, tokens or sentences. These scripts use words or sentences as an easy-to-read proxy for tokens. |
| **Overlap** | How much of the end of one chunk is repeated at the start of the next, so a fact that straddles a boundary still appears whole in at least one chunk. |
| **Step / stride** | How far the window moves each time: `step = size − overlap`. |
| **Boundary** | Where one chunk ends and the next begins. Good strategies put boundaries where the *meaning* changes. |
| **Metadata** | Extra fields stored with a chunk (source, section heading, page, parent ID) used for filtering, citations and context. |

---

## Quick reference

| # | Strategy | Boundary decided by | Best for | Script |
|---|----------|---------------------|----------|--------|
| 1 | Fixed-size | A word/token count | Baselines, logs, transcripts, uniform text | `01_fixed_size_chunking.py` |
| 2 | Recursive | Largest natural separator that fits | General-purpose default for prose | `02_recursive_chunking.py` |
| 3 | Sentence | Sentence endings | FAQs, support articles, news | `03_sentence_chunking.py` |
| 4 | Semantic | A drop in topic similarity | Long multi-topic documents, transcripts | `04_semantic_chunking.py` |
| 5 | Markdown / structural | Document headings | Docs sites, wikis, READMEs, manuals | `05_markdown_structural_chunking.py` |
| 6 | Sliding window | Dense, heavily overlapping windows | Short phrases that must never be split | `06_sliding_window_chunking.py` |
| 7 | Hierarchical | Two levels: big parents, small children | Precise search **and** full context | `07_hierarchical_chunking.py` |
| 8 | Agentic / proposition | An LLM's reading of individual facts | Fact-dense knowledge bases, compliance | `08_agentic_proposition_chunking.py` |

---

## 1. Fixed-size chunking — `01_fixed_size_chunking.py`

### What it is
The simplest strategy: cut the text every *N* words (or tokens), ignoring its content, with an optional **overlap** of *M* words between consecutive chunks.

```
 words:   [ 0 ........ 11 ]
                    [ 9 ........ 20 ]
                              [ 18 ........ 29 ]
                                        [ 27 .. 30 ]
           size = 12, overlap = 3  →  step = 9
```

### How the script implements it
- `fixed_size_chunks(text, size=12, overlap=3)` splits on whitespace and slides a 12-word window forward by `step = max(1, size − overlap) = 9` words.
- Each chunk records `start_word` and `end_word`. Storing offsets like this lets you highlight the source text later.
- The loop stops as soon as a window reaches the end, so there is no empty trailing chunk.

Sample output (note the 3 repeated words between neighbours):
```
fixed_0  0–12   "Retrieval-Augmented Generation grounds ... external documents. Chunking breaks long"
fixed_1  9–21   "Chunking breaks long documents into smaller pieces before indexing. Overlap helps preserve"
fixed_2  18–30  "Overlap helps preserve context across chunk boundaries when a sentence spans two"
fixed_3  27–31  "sentence spans two windows."
```

### Use cases
- **A baseline** to measure every smarter strategy against.
- **Unstructured, uniform text** with no reliable punctuation or headings: chat logs, speech-to-text transcripts, OCR output, system logs.
- **Very large ingestion jobs** where speed and predictability matter more than perfect boundaries.
- Cases where you need **predictable chunk sizes**, for cost estimation or batch sizing.

### Trade-offs
- ✅ Fast, simple, deterministic, and chunk sizes are uniform.
- ❌ Cuts sentences and even words in half ("…Chunking breaks long" / "documents into…"), and the embedding of a half-sentence is weaker.
- Overlap softens boundary damage but increases storage and index size by roughly `size / step`.

### Production notes
Count **tokens**, not words (for example with the embedding model's tokenizer). Common starting points are **256–512 tokens with 10–20% overlap**, tuned with evaluation.

---

## 2. Recursive chunking — `02_recursive_chunking.py`

### What it is
"Split on the biggest natural boundary you can, and only go smaller when you must." It tries a **priority list of separators**, typically paragraph → line → sentence → word:

```
 ["\n\n",  "\n",   ". ",     " "]
   paragraph  line   sentence   word        ← tried in this order
```

1. Split the text on the first separator (blank lines, i.e. paragraphs).
2. Pack consecutive pieces together until adding another would exceed `max_chars`.
3. If a single piece is *still* too big, **recurse** into it with the next, smaller separator.

The result is chunks that are as large as allowed while breaking at the most meaningful boundary available.

### How the script implements it
- `recursive_split(text, separators, max_chars=90)`:
  - returns the text as-is if it already fits;
  - skips to the next separator if the current one doesn't occur;
  - accumulates pieces into `current` while `len(candidate) <= max_chars`;
  - recurses with `rest_seps` for any single piece that is still over the limit.
- The sample document has two titled paragraphs ("Overview" and "Details"), so you can watch paragraphs stay whole while the long "Details" paragraph gets split at sentence boundaries.

### Use cases
- **The general-purpose default** for prose: knowledge-base articles, wiki pages, policies, emails, books.
- Mixed content where some sections are short and others very long.
- When you don't know much about the documents' structure in advance.

### Trade-offs
- ✅ Respects natural structure far better than fixed-size, and is still cheap and deterministic.
- ❌ Doesn't understand meaning: two unrelated paragraphs can be packed into one chunk if they fit.
- Chunk sizes vary, from tiny tail pieces up to `max_chars`.

### Production notes
This is the approach behind LangChain's widely used `RecursiveCharacterTextSplitter`. Language-specific separator lists also exist for code (split on `class`, `def`, `function`…) and for Markdown and HTML.

---

## 3. Sentence chunking — `03_sentence_chunking.py`

### What it is
Treat the **sentence** as the smallest unbreakable unit, then group *N* sentences per chunk, with an overlap measured in whole sentences.

```
 sentences:  S0  S1  S2  S3
 chunk 0:   [S0  S1]
 chunk 1:       [S1  S2]
 chunk 2:           [S2  S3]       max_sentences = 2, overlap = 1
```

### How the script implements it
- `split_sentences()` splits with the regex `(?<=[.!?])\s+`, i.e. whitespace that follows `.`, `!` or `?`.
- `sentence_chunks(max_sentences=2, overlap_sentences=1)` slides a window of sentences with `step = max_sentences − overlap_sentences`.
- Each chunk stores its `sentence_range` (`"0..1"`, `"1..2"`…) for traceability.

### Use cases
- **FAQ pages, support articles, news, documentation**, where facts are expressed one or two sentences at a time.
- **Question answering over factual text**: an answer rarely needs half a sentence.
- **Citations**: sentence-aligned chunks make it easy to highlight exactly which sentence supported an answer.

### Trade-offs
- ✅ Never splits mid-sentence, and chunks read naturally.
- ❌ Sentence length varies wildly, so chunk size does too. Cap by tokens as well as sentence count.
- ❌ The naive regex breaks on abbreviations and decimals ("Dr. Smith", "e.g. this", "v2.0 is").

### Production notes
Use a proper sentence segmenter (spaCy, NLTK `punkt`, or `pysbd`) for real text, especially multilingual text.

---

## 4. Semantic chunking — `04_semantic_chunking.py`

### What it is
Put boundaries where the **topic changes**, not where a counter runs out. Walk through the sentences and compare each with the previous one. While they are similar, keep them together; when similarity **drops sharply**, start a new chunk.

```
 Conceptual view, with real embeddings (illustrative numbers):

 sentence:     S0      S1      S2      S3      S4
 similarity:      0.4     0.3     0.02    0.5
                                   ▲
                         topic shift → boundary
 chunks:      [ S0  S1  S2 ]       [ S3  S4 ]
              billing / invoices   Kubernetes
```

### How the script implements it
- `content_words()` lowercases a sentence and removes a small list of stop words.
- `jaccard_similarity()` = shared words ÷ total distinct words, a cheap stand-in for **embedding cosine similarity**.
- `semantic_chunks(similarity_threshold=0.08)` starts a new chunk whenever the similarity between a sentence and the **previous sentence** is below the threshold.

### What to notice
Run it and you get **four** chunks, not the two you'd expect (billing vs Kubernetes): the three billing sentences are split apart. "Invoices", "payment methods" and "overdue invoices" are clearly one topic to a human, but they share almost no *literal* words, so Jaccard scores them as unrelated. The two Kubernetes sentences stay together because both contain "containers".

This is exactly why production semantic chunking uses **embeddings**: an embedding model knows that "invoice", "payment" and "billing cycle" are related even with no word overlap. Try lowering `similarity_threshold` to see how sensitive word-overlap similarity is.

### Use cases
- **Long documents that drift across topics**: meeting transcripts, podcasts, interviews, long reports, email threads.
- **Content without headings or structure**, where structural chunking has nothing to work with.
- Improving precision when one fixed-size window would otherwise mix two topics.

### Trade-offs
- ✅ Chunks are topically coherent, so embeddings are sharper and retrieval more precise.
- ❌ Ingestion is **slower and more expensive**: every sentence must be embedded.
- ❌ The threshold is data-dependent and needs tuning. Chunk sizes are unpredictable, so combine with a max-size cap.

### Production notes
A common recipe: embed each sentence (often with a small window of neighbouring sentences for stability), compute the cosine distance between neighbours, and split where the distance exceeds a **percentile** (for example the 95th) rather than a fixed number. LangChain's `SemanticChunker` and LlamaIndex's `SemanticSplitterNodeParser` implement this.

---

## 5. Markdown / structural chunking — `05_markdown_structural_chunking.py`

### What it is
Use the **document's own structure** (headings, sections, list items, table rows, HTML tags) as chunk boundaries, and **attach the heading path as metadata** so every chunk knows where it came from.

```
 # Product Guide                      ┐
 ## Authentication                    │  chunk md_0  { h1: "Product Guide", h2: "Authentication" }
 Use API keys in the ... header.      │
 Rotate keys every 90 days ...        ┘
 ## Rate Limits                       ┐
 Free tier allows 60 requests ...     │  chunk md_1  { h1: "Product Guide", h2: "Rate Limits" }
 Burst traffic ... returns HTTP 429.  ┘
```

### How the script implements it
- `markdown_chunks()` reads line by line, tracking the current `h1` and `h2`.
- On a `# ` or `## ` heading it **flushes** the buffered body lines as one chunk, tagged with the *current* heading path, and then updates the heading.
- A new `h1` resets `h2`, so stale subsection names don't leak into the next section.

### Why the metadata matters
A chunk saying *"Free tier allows 60 requests per minute"* is far more retrievable and understandable when it is known to sit under **Product Guide › Rate Limits**. Common uses of that metadata:
- **Prepend it to the text before embedding** (`"Product Guide > Rate Limits: Free tier allows…"`) so the heading's meaning is part of the vector.
- **Filter** by section ("only search the API Reference").
- **Cite** precisely ("see Product Guide › Rate Limits").

### Use cases
- **Documentation sites, developer portals, READMEs, internal wikis** (Confluence, Notion exports).
- **Policies, contracts and standards** with numbered clauses and sections.
- **HTML pages** (split on `<h1>`–`<h3>`, `<section>`), **PDFs with detectable headings**, and **code** (split on classes and functions).

### Trade-offs
- ✅ Boundaries match the author's intent, and the heading metadata is free context.
- ❌ Only as good as the document's structure: poorly formatted documents give poor chunks.
- ❌ Sections can be huge (needing a secondary split, such as recursive within a section) or tiny (merge with neighbours).

### Production notes
LangChain `MarkdownHeaderTextSplitter` / `HTMLHeaderTextSplitter`, LlamaIndex `MarkdownNodeParser`. Document-parsing tools such as Unstructured or Docling extract structure from PDFs and Office files. When joining body lines back together, keep the line breaks (`"\n".join(...)`) so list items and sentences don't run into each other.

---

## 6. Sliding-window chunking — `06_sliding_window_chunking.py`

### What it is
A fixed-size window that moves forward by a **small step relative to its size**, so the overlap is heavy and every phrase appears in several chunks. It is fixed-size chunking with overlap turned up deliberately.

```
 one two three four five six seven eight nine ten eleven twelve
 [one two three four five]
         [three four five six seven]
                  [five six seven eight nine]
                          [seven eight nine ten eleven]
                                  [nine ten eleven twelve]
      window_size = 5, step_size = 2  →  each word appears in ~2–3 windows
```

### How the script implements it
- `sliding_window_chunks(window_size=5, step_size=2)` takes `words[i : i + window_size]` for `i` in steps of 2.
- Each window records its `range` so duplicates can be traced back to the same source span.
- The numbered sample text ("one two three…") makes the overlap pattern easy to see.

### How it differs from fixed-size with overlap
The mechanism is the same; the **intent and ratio** differ. Fixed-size uses a small overlap (10–20%) to patch boundaries. A sliding window uses a large overlap (here 60%) so that **no phrase is ever stranded at the edge of a chunk**.

### Use cases
- **Short but critical phrases that must be matched whole**: error codes with context, legal clauses, drug–dosage pairs, part numbers with specifications.
- **Dense text without structure**: logs, genomic or sequence data, transcripts.
- **Token-level tasks** such as named-entity extraction over long text, where an entity cut at a boundary would be missed.

### Trade-offs
- ✅ The highest boundary-recall of any simple strategy.
- ❌ Storage and embedding cost multiply (roughly `window_size / step_size`, about 2.5× here).
- ❌ Retrieval returns **near-duplicate chunks**, wasting prompt space. Deduplicate or merge overlapping hits before sending them to the LLM.

---

## 7. Hierarchical (parent-child) chunking — `07_hierarchical_chunking.py`

### What it is
Build **two levels of chunks** linked by ID:
- **Parent chunks**: large (a whole section) and rich in context. Used for **answering**.
- **Child chunks**: small (a few words or a sentence) and precise. Used for **searching**.

```
 p_security  ("All customer data is encrypted ... streamed to your SIEM.")
   ├── p_security_ch_0  "All customer data is encrypted at rest"
   ├── p_security_ch_1  "using AES-256 and in transit using TLS"
   ├── p_security_ch_2  "1.3. Customer-managed encryption keys (CMEK) are available"
   └── ...
 p_backups   ("Automated daily snapshots run at 02:00 UTC ... retention window.")
   ├── p_backups_ch_5   "Automated daily snapshots run at 02:00 UTC"
   └── ...
```

At query time you **search children** and **return parents**. This is the indexing side of Parent-Document RAG ([`../rag_pipelines/11_parent_document_rag.py`](../rag_pipelines/11_parent_document_rag.py)).

### How the script implements it
- `build_hierarchy(sections, child_words=7)` returns:
  - `parents`: `{parent_id: full_text}`, a lookup table;
  - `children`: a list of `{child_id, parent_id, child_text}` made by cutting each parent into 7-word pieces.
- Only the **children** would be embedded and indexed. The `parent_id` on each child is the link back.

### Use cases
- **Legal, compliance and policy documents**: the matching phrase is short, but the answer needs the whole clause with its exceptions.
- **Technical manuals**: match one step, return the full procedure.
- **Any corpus where you've seen the "right chunk found, but not enough context to answer" failure.**

### Trade-offs
- ✅ Combines the precision of small chunks with the completeness of large ones.
- ❌ Two stores to keep in sync (child vectors plus a parent document store).
- ❌ Parents can be large, so cap their size or add a middle level (section → paragraph → sentence).
- Note in the output that children are cut by word count, so `"1.3. Customer-managed…"` starts mid-sentence. Using sentence or recursive chunking **for the child level** gives cleaner children.

### Production notes
LangChain `ParentDocumentRetriever`; LlamaIndex `HierarchicalNodeParser` with `AutoMergingRetriever`, which returns the parent automatically when enough of its children match.

---

## 8. Agentic / proposition chunking — `08_agentic_proposition_chunking.py`

### What it is
Instead of cutting text by position, have an **LLM read the text and rewrite it as a list of atomic, self-contained facts**, called **propositions**. Each proposition:
- states **exactly one** fact,
- makes sense **on its own** (pronouns and references resolved),
- is short enough to embed precisely.

This idea comes from *Dense X Retrieval: What Retrieval Granularity Should We Use?* (Chen et al., 2023), which found that proposition-level indexing improved retrieval over passage- or sentence-level indexing on several benchmarks.

```
 "Maya leads the Data Platform team, and her team maintains the feature store."
            ▼  LLM decomposition
 prop_0: "Maya leads the Data Platform team."
 prop_1: "Maya's Data Platform team maintains the feature store."   ← ideal (pronoun resolved)
```

### How the script implements it
- `extract_propositions()` simulates the LLM with a simple rule: normalise `", while "` to `", and "`, then split on `", and "`.
- Each proposition keeps a link to its `source_sentence`, for citations and debugging.

### What to notice
The script outputs **"her team maintains the feature store."** On its own, that proposition is ambiguous: *whose* team? A real proposition chunker, an LLM prompted to *"decompose into standalone facts and replace pronouns with the entities they refer to"*, would output **"Maya's Data Platform team maintains the feature store."** That coreference resolution is the main reason to use an LLM here rather than rules.

### Use cases
- **Fact-dense knowledge bases**: product specs, HR policies, compliance rules, where each question targets one specific fact.
- **Building knowledge graphs**: propositions convert naturally into (subject, relation, object) triples ([`../rag_pipelines/08_graph_rag.py`](../rag_pipelines/08_graph_rag.py)).
- **Fact-checking and citation**: each retrieved unit is one checkable claim.
- **Agentic chunking variants**, where an LLM also decides *which group* each proposition belongs to, building topic-coherent chunks from propositions.

### Trade-offs
- ✅ The most precise retrieval units, with each chunk meaningful on its own.
- ❌ **Expensive and slow to ingest**: an LLM call per passage, which matters for large corpora.
- ❌ The LLM may drop nuance, merge facts or hallucinate during rewriting. Keep the source text linked and validate.
- ❌ Many tiny chunks, which may need regrouping (or parent links) to give the generator enough context.

---

## Side-by-side comparison

| Strategy | Respects meaning | Ingestion cost | Chunk size predictability | Context per chunk | Typical failure |
|----------|------------------|----------------|---------------------------|-------------------|-----------------|
| Fixed-size | ✗ | Very low | High | Medium | Splits sentences and facts |
| Recursive | Partly (structure) | Low | Medium | Medium | Packs unrelated paragraphs together |
| Sentence | Partly (sentences) | Low | Low | Low–medium | Abbreviations break splitting |
| Semantic | ✓ (topics) | Medium–high (embeddings) | Low | Medium | Threshold tuning; cost |
| Markdown / structural | ✓ (author's structure) | Low | Low | High (with headings) | Bad formatting → bad chunks |
| Sliding window | ✗ | Medium (duplication) | High | Medium | Duplicate hits fill the prompt |
| Hierarchical | Depends on levels | Medium | Medium | High (parent) | Parents too large |
| Proposition | ✓✓ (facts) | High (LLM) | Medium | Low (one fact) | LLM rewriting errors; cost |

---

## Choosing a strategy

```
 Does the document have reliable headings / sections?
 ├── Yes → Markdown / structural (5), with recursive (2) inside large sections
 └── No
     ├── Is it long and drifts between topics (transcripts, reports)?
     │   └── Yes → Semantic (4)
     ├── Is it short factual content (FAQs, specs, policies)?
     │   └── Yes → Sentence (3), or Proposition (8) if budget allows
     └── Unsure / mixed → Recursive (2)  ← the safe default

 Then ask:
 • Do retrieved chunks lack the context needed to answer? → add Hierarchical (7)
 • Are critical short phrases being split across chunks?  → Sliding window (6)
 • Just need a baseline to measure against?               → Fixed-size (1)
```

Many production pipelines **mix strategies per document type**: structural for docs, semantic for transcripts, sentence for FAQs, all feeding one index with a `doc_type` metadata field.

---

## Tuning tips that apply to every strategy

1. **Measure, don't guess.** Build 30–100 real questions with known answers and compare strategies on retrieval hit rate and answer quality ([`../ai_rag_concepts/05_rag_evaluation_metrics.py`](../ai_rag_concepts/05_rag_evaluation_metrics.py)).
2. **Size in tokens.** Start around 256–512 tokens for Q&A and larger (512–1024) for summarisation-style questions, then tune.
3. **Overlap of 10–20%** is a reasonable default for fixed and recursive chunking. More overlap rarely helps more than better boundaries do.
4. **Always store metadata**: source document, section/heading path, page, offsets, timestamps, access-control tags ([`../ai_rag_concepts/04_metadata_filtering_acl.py`](../ai_rag_concepts/04_metadata_filtering_acl.py)).
5. **Make chunks self-describing.** Prepending the document title or heading path to each chunk before embedding ("contextual chunk headers") often gives a large retrieval improvement for little effort.
6. **Deduplicate and track changes.** Re-chunk and re-embed only documents that changed ([`../ai_rag_concepts/12_index_dedup_and_updates.py`](../ai_rag_concepts/12_index_dedup_and_updates.py)).
7. **Read your chunks.** Print a random sample and ask: "Could a human answer a question from this chunk alone?" If not, the retriever won't either.

---

## How to run

**Requirements:** Python **3.10+** (the scripts use `list[str]` and `X | None` type hints). No third-party packages.

From the repository root:

```bash
python chunking_strategies/01_fixed_size_chunking.py
python chunking_strategies/02_recursive_chunking.py
# ...and so on for 03–08
```

Each script prints its chunks as dictionaries (IDs, ranges, metadata, text). Try changing the size, overlap or threshold parameters at the bottom of each file and re-running. That is the quickest way to build intuition for the trade-offs above.

### Related folders
- [`../rag_pipelines/`](../rag_pipelines/): end-to-end RAG patterns that consume these chunks.
- [`../ai_rag_concepts/`](../ai_rag_concepts/): retrieval, re-ranking, evaluation and other building blocks.
