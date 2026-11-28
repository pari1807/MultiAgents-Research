"""Build comprehensive Jupyter Notebook describing the multi-agent literature review architecture."""

import json
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent

nb = {
    "cells": [],
    "metadata": {
        "language_info": {
            "name": "python",
            "version": "3.12.0"
        },
        "orig_nbformat": 4
    },
    "nbformat": 4,
    "nbformat_minor": 2
}

def add_md(source: str):
    nb["cells"].append({
        "cell_type": "markdown",
        "metadata": {},
        "source": [line + "\n" for line in source.strip().split("\n")]
    })

def add_code(source: str):
    nb["cells"].append({
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": [line + "\n" for line in source.strip().split("\n")]
    })

# Section 1
add_md("""# Evidence-Grounded Multi-Agent Academic Literature Review
## Complete System Architecture, Multi-Agent Communication & RAG Pipeline Walkthrough

This notebook provides an in-depth, end-to-end architectural guide to the **Multi-Agent Literature Review System**.
It details:
1. **High-Level System Architecture & Layered Design**
2. **The 6 Specialized Agents: Roles, Guardrails & Execution Flow**
3. **Inter-Agent Communication & Pydantic Data Contracts**
4. **Orchestration & Workflow Concurrency (Fan-out / Fan-in)**
5. **RAG Subsystem (PyMuPDF Ingestion, Sentence Transformers, Persistent ChromaDB)**
6. **Deterministic Citation Verification Gate**
7. **Live Interactive Python Code Walkthroughs**
""")

# Section 2
add_md("""---
## 1. High-Level System Architecture

The application is structured into three distinct tiers:
- **Presentation Tier**: Streamlit reactive dashboard with a modern component hierarchy (Library, New Review, Live Execution, and Report Viewer).
- **Service & State Tier**: FastAPI asynchronous application with SQLite metadata persistence (`data/research.db`).
- **Intelligence & Retrieval Tier**: Microsoft Agent Framework orchestrating 6 typed agents against local **ChromaDB** vector storage and local **Ollama** models.

```
+-------------------------------------------------------------------------------------------------------+
|                                    STREAMLIT FRONTEND (PORT 8501)                                     |
|  [ Dashboard ]  [ Research Library ]  [ New Review ]  [ Live Execution ]  [ Validated Report ]        |
+-------------------------------------------------------------------------------------------------------+
                                                   | HTTP REST / Bearer Token
                                                   v
+-------------------------------------------------------------------------------------------------------+
|                                    FASTAPI BACKEND (PORT 8000)                                        |
|  /api/v1/health       /api/v1/documents       /api/v1/research/start       /api/v1/reports            |
+-------------------------------------------------------------------------------------------------------+
                                                   | Background Task Spawn
                                                   v
+-------------------------------------------------------------------------------------------------------+
|                                    RESEARCH PIPELINE ORCHESTRATION                                    |
|                                                                                                       |
|    1. Query Planning        2. Evidence Retrieval      3. Thematic Synthesis                          |
|   +------------------+     +--------------------+     +---------------------+                         |
|   |   QueryAgent     | --> |   RetrievalAgent   | --> |    SummaryAgent     |                         |
|   +------------------+     +--------------------+     +---------------------+                         |
|                                                                  |                                    |
|                                            +---------------------+---------------------+              |
|                                            | (Concurrent Critics: asyncio.gather)      |              |
|                                            v                                           v              |
|                               +------------------------+                  +------------------------+  |
|                               |     FactCheckAgent     |                  |   ContradictionAgent   |  |
|                               | (Evidence Entailment)  |                  | (Cross-Paper Conflict) |  |
|                               +------------------------+                  +------------------------+  |
|                                            |                                           |              |
|                                            +---------------------+---------------------+              |
|                                                                  v                                    |
|                                                       +--------------------+                          |
|                                                       |    WriterAgent     |                          |
|                                                       +--------------------+                          |
|                                                                  |                                    |
|                                                                  v                                    |
|                                                       +--------------------+                          |
|                                                       | Citation Validator | (Deterministic Gate)     |
|                                                       +--------------------+                          |
+-------------------------------------------------------------------------------------------------------+
        |                                                              |
        v                                                              v
+---------------------------------------+              +---------------------------------------+
|     PERSISTENT VECTOR STORE (RAG)     |              |       RELATIONAL METADATA STORE       |
| ChromaDB (data/chroma_db)             |              | SQLite (data/research.db)             |
| Local BAAI/bge-small-en-v1.5 Vectors  |              | Documents, Sessions, Claims, Events   |
+---------------------------------------+              +---------------------------------------+
```
""")

# Section 3
add_md("""---
## 2. The 6 Specialized Agents & Functional Responsibilities

Each agent in the pipeline is strictly isolated, receives minimal typed inputs, and enforces domain-specific guardrails:

| Agent Name | Input Schema | Output Schema | Primary Responsibility & Role | Anti-Hallucination Guardrail |
| :--- | :--- | :--- | :--- | :--- |
| **1. QueryAgent** | `QueryAgentInput` (Question, Domain, Period) | `QueryPlan` (List of typed `SubQuery` items) | Deconstructs the research question into targeted search subqueries with specific intents and themes. | Cannot formulate answers or findings; only plans search angles. |
| **2. RetrievalAgent** | `RetrievalAgentInput` (Subqueries, Corpus ID) | `RetrievalAgentOutput` (Ranked `Passage` items) | Queries ChromaDB using dense embeddings, applies thresholding, deduplication, and paper-diversity caps. | Zero generation; returns purely authentic original passage text verbatim. |
| **3. SummaryAgent** | `SummaryAgentInput` (Retrieved Passages) | `SummaryDraft` (Thematic Draft + Atomic `ResearchClaim` items) | Synthesizes retrieved evidence into structured themes and outputs atomic claims tied to passage IDs. | Strictly forbidden from stating any claim without source passage IDs. |
| **4. FactCheckAgent** | `FactCheckAgentInput` (Claims + Source Passages) | `FactCheckAgentOutput` (`FactCheckResult` per claim) | Critic 1: Rigorously verifies if each atomic claim is logically entailed by the referenced passages. | Critic-only role. Flags ungrounded statements as `REFUTED` or `NOT_ENOUGH_INFO`. |
| **5. ContradictionAgent**| `ContradictionAgentInput` (Findings across papers) | `ContradictionReport` (Structured Conflicts) | Critic 2: Scans multi-paper evidence to find opposing empirical findings and explanations. | Distinguishes methodological variations from genuine factual disagreements. |
| **6. WriterAgent** | `WriterAgentInput` (Approved Claims, Conflicts) | `WriterAgentOutput` + `CitationManager` Validation | Compiles cohesive literature review, orders themes, formats citations, and generates final report. | **Deterministic Release Gate**: Discards any claim not verified by FactCheckAgent. |
""")

# Section 4
add_md("""---
## 3. Inter-Agent Communication & Pydantic Data Contracts

Agents never exchange arbitrary strings. They communicate strictly via **immutable Pydantic v2 models** scoped to a shared `ResearchState`:

```
ResearchState
 ├── research_id: str (UUID4)
 ├── corpus_id: str
 ├── research_question: str
 ├── query_plan: QueryPlan
 ├── retrieved_passages: list[Passage]
 ├── summary_draft: SummaryDraft
 ├── fact_check_results: list[FactCheckResult]
 ├── contradiction_report: ContradictionReport
 ├── approved_claims: list[ResearchClaim]
 ├── dropped_claims: list[str]
 ├── final_report: LiteratureReviewReport
 └── execution_logs: list[AgentExecutionEvent]
```

### Flow of Contracts Between Agents:
1. `QueryAgentInput(research_question)` -> **QueryAgent** -> `QueryPlan(sub_queries)`
2. `RetrievalAgentInput(sub_queries)` -> **RetrievalAgent** -> `RetrievalAgentOutput(results)`
3. `SummaryAgentInput(retrieved_passages)` -> **SummaryAgent** -> `SummaryDraft(claims)`
4. `FactCheckAgentInput(claims, passages)` -> **FactCheckAgent** -> `FactCheckAgentOutput(verdicts)`
5. `ContradictionAgentInput(findings_by_paper)` -> **ContradictionAgent** -> `ContradictionReport(contradictions)`
6. `WriterAgentInput(approved_claims, contradictions)` -> **WriterAgent** -> `LiteratureReviewReport`
""")

# Section 5
add_md("""---
## 4. Concurrent Critic Workflow (Fan-out / Fan-in)

The workflow orchestration (`orchestration/research_pipeline.py`) implements parallel critic evaluation:

```
                  [ SummaryAgent Drafts Claims ]
                                 |
                 +---------------+---------------+
                 |                               |
                 v (asyncio.gather)              v (asyncio.gather)
      [ FactCheckAgent Critic ]       [ ContradictionAgent Critic ]
      (Verifies each atomic claim)    (Identifies cross-paper conflicts)
                 |                               |
                 +---------------+---------------+
                                 | (Fan-in)
                                 v
                     [ CitationManager Gate ]
                    (Strips unapproved claims)
                                 |
                                 v
                     [ WriterAgent Finalizes ]
```

Both critic agents run concurrently via `asyncio.gather`. Their results are merged before the Citation Validator verifies passage IDs and page numbers against the physical corpus.
""")

# Section 6
add_md("""---
## 5. RAG Pipeline Mechanics (PyMuPDF + Embeddings + ChromaDB)

### Stage A: Ingestion & Boundary-Preserving Chunking
1. **PyMuPDF Validation**: Validates file magic bytes (`%PDF-`), enforces size limits (25MB), and parses page by page.
2. **Page-Boundary Chunking**: Chunks are calculated using word-level sliding windows (default 350 words, 50 word overlap) **strictly restricted within individual pages**. A chunk NEVER crosses page boundaries, guaranteeing that page citations (`p. 3`) are 100% physically authentic.
3. **Stable IDs**: Every chunk receives a deterministic passage ID: `P_{paper_hash}_C{chunk_idx}`.

### Stage B: Dense Vector Representation
- Model: `BAAI/bge-small-en-v1.5` (Sentence-Transformers).
- Runs 100% locally on CPU or GPU.
- Produces normalized 384-dimensional dense vectors.

### Stage C: ChromaDB Persistence & Multi-Filter Retrieval
- Persisted locally under `data/chroma_db`.
- Query embeddings are matched using cosine similarity.
- Post-retrieval filters:
  - Minimum similarity threshold: `min_similarity = 0.15`
  - Max passages per paper cap: `max_passages_per_paper = 3` (ensures diversity across authors)
  - Top-K ranked evidence passages returned to the Retrieval Agent.
""")

# Section 7
add_md("""---
## 6. Live Interactive Code Walkthrough

Let us test and inspect each component live using Python code cells!
""")

# Code Cell 1: Verify Configuration & System Settings
add_code("""# Cell 1: Central Configuration & Active Settings
import sys
from pathlib import Path

ROOT_DIR = Path('.').resolve()
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from config import get_settings

settings = get_settings()
print("=" * 60)
print(f"Active LLM Provider : {settings.llm_provider.upper()}")
print(f"Ollama Base URL     : {settings.ollama_base_url}")
print(f"Ollama Model        : {settings.ollama_model}")
print(f"Embedding Model     : {settings.embedding_model}")
print(f"Chroma Directory    : {settings.chroma_persist_directory}")
print(f"Database URL        : {settings.database_url}")
print("=" * 60)
""")

# Code Cell 2: Database & Indexed Corpus Inspection
add_code("""# Cell 2: Inspecting Relational Database & Corpus Collections
from database.connection import build_engine, build_session_factory
from database.repository import Repository

engine = build_engine()
repo = Repository(build_session_factory(engine))

docs = repo.list_documents()
print(f"Total Indexed Documents in SQLite: {len(docs)}")
for doc in docs:
    print(f"- [{doc.corpus_id}] {doc.title} ({doc.page_count} pages) - Filename: {doc.filename}")
""")

# Code Cell 3: Live Vector Store & Semantic RAG Retrieval
add_code("""# Cell 3: Live Semantic Vector Search with ChromaDB
from rag.vector_store import VectorStore
from rag.embedding_service import EmbeddingService
from rag.retriever import Retriever

vector_store = VectorStore(settings.chroma_persist_directory)
embedding_service = EmbeddingService(settings.embedding_model)
retriever = Retriever(vector_store, embedding_service)

query = "How does chunking strategy affect retrieval accuracy and hallucination?"
print(f"Searching corpus 'rag-demo' for query: '{query}'\\n")

results = retriever.search(corpus_id="rag-demo", query=query, top_k=4)
print(f"Retrieved {len(results)} Evidence Passages:")
for i, passage in enumerate(results, 1):
    print(f"\\n[{i}] Passage ID: {passage.passage_id}")
    print(f"    Paper: {passage.paper_title} (Page {passage.page_number})")
    print(f"    Relevance Score: {passage.relevance_score:.4f}")
    print(f"    Excerpt: {passage.text[:140]}...")
""")

# Code Cell 4: Inspecting Pydantic Contracts & State Transitions
add_code("""# Cell 4: Verifying Agent Input/Output Schemas and Scoped State
from core.schemas import SubQuery, QueryPlan, ResearchClaim, Verdict, FactCheckResult
from core.state import ResearchState, ResearchStatus

state = ResearchState(
    research_question="What are the trade-offs of chunking strategies in academic RAG?",
    corpus_id="rag-demo",
    workflow_status=ResearchStatus.RUNNING
)

state.query_plan = QueryPlan(
    research_question=state.research_question,
    sub_queries=[
        SubQuery(query_id="Q01", query="fixed chunking vs semantic chunking", theme="Chunking", search_intent="comparison"),
        SubQuery(query_id="Q02", query="hallucination rates in dense retrieval", theme="Hallucination", search_intent="metrics")
    ]
)

print(f"State Research ID: {state.research_id}")
print(f"Planned Sub-Queries: {len(state.query_plan.sub_queries)}")
for sq in state.query_plan.sub_queries:
    print(f"  * [{sq.query_id}] ({sq.theme}) {sq.query}")
""")

# Code Cell 5: Testing Local LLM Client Connectivity (Ollama)
add_code("""# Cell 5: Connecting to Local Ollama Provider
from core.llm_client import LLMClient

try:
    llm = LLMClient(settings)
    print(f"Successfully initialized LLMClient with provider: '{llm.provider}' and model: '{llm.model}'")
except Exception as e:
    print(f"LLM Initialization error: {e}")
""")

# Code Cell 6: Demonstrating Deterministic Citation Validation Gate
add_code("""# Cell 6: Citation Manager & Release Gate Demonstration
from services.citation_manager import CitationManager
from core.schemas import ResearchClaim, Passage, Verdict, FactCheckResult

p1 = Passage(
    corpus_id="rag-demo", passage_id="P1_C1", paper_id="P1", paper_title="Chen et al.",
    authors=["Chen"], publication_year=2023, file_name="chen.pdf",
    page_number=2, chunk_index=1, start_offset=0, end_offset=100,
    text="Fixed chunk size of 256 tokens achieves highest precision.", relevance_score=0.95
)

valid_claim = ResearchClaim(
    claim_id="C01", theme="Chunking", claim="Fixed chunk size of 256 tokens achieves highest precision.",
    claim_type="research_finding", source_passage_ids=["P1_C1"], confidence=0.95
)

hallucinated_claim = ResearchClaim(
    claim_id="C02", theme="Chunking", claim="Chunking of 5000 tokens is optimal.",
    claim_type="research_finding", source_passage_ids=["P999_C999"], confidence=0.5
)

fact_checks = [
    FactCheckResult(claim_id="C01", verdict=Verdict.SUPPORTED, reasoning="Entailed by text", supporting_passage_ids=["P1_C1"], confidence=0.95),
    FactCheckResult(claim_id="C02", verdict=Verdict.NOT_ENOUGH_INFO, reasoning="Not found in corpus", supporting_passage_ids=[], confidence=0.1)
]

print("Simulating Citation Validation Gate:")
for claim, check in zip([valid_claim, hallucinated_claim], fact_checks):
    is_valid = (check.verdict == Verdict.SUPPORTED) and all(pid in [p1.passage_id] for pid in claim.source_passage_ids)
    if is_valid:
        print(f"Claim '{claim.claim_id}' APPROVED: Grounded in genuine corpus passage {claim.source_passage_ids}")
    else:
        print(f"Claim '{claim.claim_id}' REJECTED & EXCLUDED: Failed evidence check ({check.verdict.value})")
""")

target_file = ROOT_DIR / "System_Architecture_and_Walkthrough.ipynb"
with open(target_file, "w", encoding="utf-8") as f:
    json.dump(nb, f, indent=2)

print(f"Successfully generated comprehensive notebook: {target_file}")
