# Part 2 – Intelligent RAG system integrated as a tool in an AI agent (Big Data option)

Domain: **Big Data technologies for Industry 4.0** (Hadoop, Spark, Kafka, NoSQL, lakehouse, IIoT,
predictive maintenance, steel defect inspection, OEE…). The agent assists engineers of a steel plant: it
combines course knowledge (RAG), the plant's production database (SQL) and exact computation (calculator).

Everything runs **locally and for free**: LLM and embeddings are served by [Ollama](https://ollama.com),
orchestration with **LangChain**, vectors in **ChromaDB**.

## Installation
```
ollama pull qwen2.5:3b          # LLM with tool calling (qwen2.5:7b is more reliable but slower)
ollama pull bge-m3              # embedding model (multilingual, 1024 dimensions)
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py ingest           # build the vector store + the SQLite plant database
```

## Commands (demo)
| Command | What it shows |
|---|---|
| `python main.py ingest` | document processing → chunking → embeddings → ChromaDB (+ SQLite DB) |
| `python main.py ask "What is the ISR in Kafka?"` | full RAG answer with retrieved chunks and cited sources |
| `python main.py ask "..." --mode semantic` / `bm25` / `hybrid` | compare retrieval modes on one question |
| `python main.py ask "..." --category streaming --min-year 2025 --level beginner` | metadata filtering |
| `python main.py eval [--answers]` | retrieval metrics semantic vs BM25 vs hybrid (+ answer relevance) |
| `python main.py compare-chunking` | fixed-size vs markdown/contextual chunking |
| `python main.py metadata-demo [--answers]` | benefit of metadata (filtering + citation) |
| `python main.py agent` | scripted agent demo: 5 questions using 1, 2 or 3 tools |
| `python main.py agent "question"` / `python main.py chat` | free questions to the agent |
| `python main.py --llm qwen2.5:7b --embed nomic-embed-text --k 6 ...` | change models / top-k live |

All parameters are in `config.yaml` (models, chunk size/overlap, chunking strategy, top-k, hybrid
weights, RRF constant, number of candidates, agent max steps).

## 1. Knowledge base and metadata (requirement 7 – manual creation)
`knowledge_base/` contains **13 markdown documents** written for the option. Each one starts with YAML
metadata:

```yaml
doc_id: KB04
title: Apache Kafka - distributed event streaming
category: streaming          # storage | processing | streaming | architecture | industrial_iot | industrial_analytics | governance
technologies: [Kafka, Kafka Connect, Kafka Streams]
level: intermediate          # beginner | intermediate | advanced
year: 2025
source: Course notes - Big Data option, based on Apache Kafka documentation
author: Group project team
language: en
```
During chunking every chunk inherits the document metadata and gets its own `chunk_id`, `chunk_index`
and `section` (markdown header).

**Benefit of metadata demonstrated: metadata-based filtering** (`python main.py metadata-demo`).
"How does replication work and what is the default replication factor?" is ambiguous: HDFS, Kafka and
Cassandra all replicate. Without filter the top-4 mixes HDFS, Kafka and Cassandra chunks and the LLM
receives contradictory contexts. With `category=streaming` only Kafka chunks are retrieved (precise answer
about `replication.factor`, ISR, `min.insync.replicas`); with `category=storage` only HDFS/Cassandra.
A combined filter `year >= 2025 AND level = beginner` shows **freshness** and **audience** filtering.
Metadata also gives **traceability**: each answer lists its sources (doc id, title, source, year), and the LLM
cites `[KBxx]` ids. The agent itself can pass a `category` to the RAG tool.

## 2. RAG pipeline (requirement 8)
| Step | Implementation (`src/`) |
|---|---|
| Document processing | `knowledge_base.py`: reads markdown, parses YAML front matter → LangChain `Document`s |
| Chunking | `MarkdownHeaderTextSplitter` (one chunk never spans 2 sections) + `RecursiveCharacterTextSplitter` (700 chars, 100 overlap) → 80 chunks |
| Embeddings | `OllamaEmbeddings(bge-m3)` – 1024-dim dense vectors |
| Vector storage | `Chroma` (persistent, `chroma_db/`, cosine distance, HNSW index) |
| Retrieval | `retrieval.py`: semantic, BM25 or hybrid, top-k = 4, optional metadata filter |
| Generation | `rag.py`: prompt "answer only from context, cite [KBxx], say I don't know otherwise", `ChatOllama(qwen2.5:3b)`, temperature 0 |

## 3. Enhancement (requirement 9): hybrid search + metadata filtering + improved chunking
**Hybrid search** = semantic search (embeddings, understands paraphrases) + **BM25** keyword search
(exact terms: `min.insync.replicas`, `spark.sql.shuffle.partitions`, `C-MAPSS`, `ISO 10816`…), fused with
**weighted Reciprocal Rank Fusion**:

  score(d) = w_sem / (60 + rank_sem(d)) + w_bm25 / (60 + rank_bm25(d))

RRF works on ranks, so the two score scales (cosine vs BM25) don't need normalising; a chunk ranked well by
both retrievers rises to the top. Each retriever returns 20 candidates before fusion.

**Evaluation** (`python main.py eval`): 24 questions with known source document (`data/eval_questions.json`),
13 "keyword" questions (exact technical terms) and 11 "semantic" questions (paraphrases without the
document's vocabulary). Document-level metrics, k = 4:

| Mode | Hit@1 | Hit@4 (recall) | MRR |
|---|---|---|---|
| semantic (bge-m3) | 0.92 | 0.96 | 0.938 |
| BM25 | 0.92 | 1.00 | 0.958 |
| **hybrid (RRF)** | **0.96** | **1.00** | **0.972** |

* Semantic alone misses "How can a cluster keep working when a whole rack of servers goes down?" (HDFS rack
  awareness not in the top 4) and ranks Sparkplug B second; BM25 alone ranks some paraphrased questions second.
* Hybrid keeps the best of both: 100 % keyword questions at rank 1 and recall 1.00 on all questions.
* With `--answers`, the LLM answers are generated with semantic and hybrid contexts and scored by the presence of
  expected keywords (answer relevance).
* Honest note: with a strong embedding model (bge-m3) and a small base the gain is moderate; it grows with
  a weaker embedding (`--embed nomic-embed-text`) and with larger, more technical knowledge bases.

* Answer relevance (`eval --answers`, expected keywords present in the LLM answer): 0.94 with semantic and
  0.94 with hybrid contexts. The gain is in retrieval ranking; on this small base the 3B LLM already
  answers well once the right document is anywhere in the top 4.

**Improved chunking** (`python main.py compare-chunking`): markdown-header chunking with a contextual header
`[Document title > Section]` prepended to each chunk (80 chunks) vs. fixed-size chunking (63 chunks).
Measured effect on this base: hybrid MRR 0.969 → 0.972, otherwise identical. The main benefit is qualitative:
every chunk stays inside one section and carries its `section` metadata, so cited passages are coherent.

## 4. RAG as a tool inside an AI agent (requirement 10)
`src/tools.py` defines 3 LangChain tools; `src/agent.py` the agent loop.

| Tool | Role | Why the LLM needs it |
|---|---|---|
| `knowledge_base_search(query, category?)` | the RAG retriever (hybrid + metadata filter) | concepts, definitions, formulas (OEE, MTBF…) |
| `sql_query(query)` | read-only SELECT on the plant's SQLite DB (machines, production, defects) | real plant figures the LLM cannot know |
| `calculator(expression)` | safe AST-based arithmetic | LLMs are unreliable at computing |

**How the LLM and the tools interact**
1. `llm.bind_tools(tools)` sends each tool's **name, description and JSON schema** of its arguments to the LLM.
   The description is the only thing the LLM knows about a tool (the SQL tool's description includes the DB schema).
2. For each question, the LLM **decides**: answer directly, or return structured **tool calls** `{name, args}`.
   The LLM never executes anything itself.
3. The agent runtime (Python loop) **executes** the tool and sends the result back as a `ToolMessage`
   (observation) linked to the call id.
4. The LLM reads the observations and **reasons again**: another tool (e.g. SQL → knowledge base → calculator)
   or the final answer. Loop limited to `agent_max_steps` (6).
5. The final answer combines the tool outputs and cites the knowledge-base ids.
Every step (tool chosen, arguments, observation, final answer) is printed during the demo.

Example – "What was the OEE of machine M1 on 2026-11-30?":
`knowledge_base_search("OEE formula")` → OEE = Availability × Performance × Quality [KB12] →
`sql_query("SELECT * FROM production WHERE machine_id='M1' AND day='2026-11-30'")` → planned 960 min,
stop 145 min, cycle 4 s, 8822 parts, 8751 good → `calculator("((960-145)/960)*(4.0*8822/((960-145)*60))*(8751/8822)")`
→ 0.6077 → "OEE ≈ 60.8 % [KB12]".

**Demo results** (`python main.py agent`, qwen2.5:3b, full transcript in `agent_demo_output.txt`, ~1 min):

| Question | Tools chosen by the LLM | Result |
|---|---|---|
| OEE of M1 on 2026-11-30 | knowledge base → SQL → calculator | 0.6077 ≈ 60.8 % ✔ |
| Top defect on line L1 + its appearance | SQL → knowledge base (searches the defect returned by SQL) | rolled-in scale, 163, "flaky irregular marks" [KB10] ✔ |
| Kafka ISR and acks=all | knowledge base only | ✔ |
| 18848 / 19271 × 100 | calculator only | 97.80 ✔ |
| MTBF and availability | calculator (×2) | 300 h, 98.04 % ✔ (formula recalled, not retrieved) |

**Agent-runtime safeguards** (needed with a small 3B local model, explained in `src/agent.py`):
* **one tool per step** (ReAct discipline): if the LLM requests several tools at once, only the first one is run
  and the others receive a "skipped" observation, so the next call can use the previous result
  (e.g. search the knowledge base for the defect type that SQL returned);
* **reminder** when the LLM writes "let's use the calculator…" instead of actually emitting the call (max 2);
* **argument cleaning** when the model wraps a value as `{"type": "string", "value": ...}`;
* database times stored in seconds so the OEE formula needs no unit conversion;
* SQL tool is read-only (`mode=ro`, single SELECT), the calculator evaluates a restricted AST (no `eval`).

Limits: a 3B model sometimes uses a formula from memory instead of retrieving it, or words the final answer
loosely. `qwen2.5:7b` is more reliable but too slow on a 4 GB GPU (55 % CPU offload) for a live demo; with a
bigger GPU, run `python main.py --llm qwen2.5:7b agent`.

## Files
```
config.yaml               all parameters
main.py                   CLI (ingest / ask / eval / compare-chunking / metadata-demo / agent / chat)
knowledge_base/*.md       13 documents + YAML metadata
data/eval_questions.json  evaluation set (question, gold document, type, expected keywords)
data/factory.db           plant database (created by ingest)
src/common.py             config + Ollama model factories
src/knowledge_base.py     loading + metadata + chunking strategies
src/retrieval.py          ChromaDB indexing, semantic / BM25 / hybrid RRF retrieval, metadata filters
src/rag.py                prompt + generation + citations
src/evaluation.py         Hit@k, MRR, answer relevance
src/factory_db.py         SQLite plant database generator
src/tools.py              the 3 agent tools
src/agent.py              tool-calling agent loop with trace
```
