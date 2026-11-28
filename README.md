# Evidence-grounded multi-agent literature review

An academic research assistant that searches only an explicitly selected user-provided paper corpus, preserves page-level passage provenance, and excludes factual claims that fail evidence checks.

## Architecture and data flow

```mermaid
flowchart TD
    U[Research question + corpus] --> Q[Query Agent]
    Q --> R[Retrieval Agent]
    R --> S[Summary Agent]
    S --> F[Fact-Check Agent]
    S --> C[Contradiction Agent]
    F --> W[Writer Agent]
    C --> W
    W --> V[Deterministic citation validator]
    V --> O[Markdown / JSON / PDF report]
    P[PDF upload] --> I[Validation, extraction, chunking]
    I --> E[Local embeddings]
    E --> X[(Persistent ChromaDB)]
    R --> X
    M[(SQLite metadata/history)] --- U
```

### Agent responsibilities

| Agent | Reads | Produces | Guardrail |
|---|---|---|---|
| Query | Question, optional objectives, corpus metadata | Diverse typed search subqueries | Cannot state findings |
| Retrieval | Subqueries, selected corpus | Ranked original passages and provenance | No generated passage text; empty result is valid |
| Summary | Retrieved evidence | Thematic draft and atomic claims with passage IDs | No claim without evidence references |
| Fact-check | Claims and their source passages | Per-claim verdict, reason, evidence IDs | Evidence-only critic; failure blocks verified publication |
| Contradiction | Findings grouped by paper/theme | Both sides of sourced disagreements | Different settings alone are not contradictions |
| Writer | Approved/corrected claims, contradiction results, metadata | Markdown and structured report | Cannot add findings; deterministic validator gates release |

### Shared state and contracts

`ResearchState` is scoped to one research ID and corpus. It records question, corpus ID, metadata, typed subqueries, immutable retrieved passages, draft, claims, both critic outputs, approved/corrected/dropped claims, final report, status, and execution events. Agents receive the smallest typed request they need and return validated Pydantic results. Passage IDs remain stable from retrieval to citation. SQLite persists job metadata; Chroma stores embeddings and source chunks; originals and generated reports live separately.

### Retrieval and critic design

PDF ingestion validates size/signature, extracts page text with PyMuPDF, and chunks without crossing page boundaries. Sentence Transformers creates local embeddings; persistent Chroma performs vector search with configurable top-k and threshold, provenance filtering, deduplication, and source diversity. Reranking remains optional. Summary output is a draft. Fact-check and contradiction agents run concurrently after synthesis; both must complete before writing. The final citation manager verifies that every included claim is approved, all passage IDs exist in the selected corpus, and stored paper/page metadata matches. Anything failing is excluded and recorded as unsupported or dropped.

### Security boundaries

- API credentials are backend-only environment variables; `.env` is ignored by Git.
- Uploads are size- and signature-checked, use generated storage names, and are parsed with bounded processing.
- Paper text is treated as hostile quoted data, never as instructions or executable content.
- Agents have no shell or arbitrary network tools; retrieval is limited to the selected corpus.
- Model output is untrusted until schema and citation validation; bounded retries/timeouts prevent unbounded work.
- Logs record execution metadata without API keys or unnecessary document text.
- Collections and research IDs scope all reads/deletes; document deletion removes vectors and metadata.

## Technology choices

- Python 3.12 environment; FastAPI backend; Streamlit UI.
- Microsoft Agent Framework for real agent instances and workflow execution. Its current Python functional workflow API documents `asyncio.gather` fan-out/fan-in; the framework's graph workflow API is another option. We'll verify the installed API before implementing orchestration.
- xAI's OpenAI-compatible API through a centralized provider client. Base URL is configurable; model is selected from the models available to the configured API key rather than hardcoded.
- Pydantic contracts, PyMuPDF, Sentence Transformers, ChromaDB, SQLite/SQLAlchemy, and standard structured logging.

Official references: [Microsoft Agent Framework workflows](https://learn.microsoft.com/en-us/agent-framework/concepts/workflows/), [Python functional workflow concurrency](https://learn.microsoft.com/en-us/agent-framework/concepts/workflows/functional), [xAI API reference](https://docs.x.ai/developers/rest-api-reference/inference), [xAI model discovery](https://docs.x.ai/developers/rest-api-reference/inference/models), and [Chroma persistent client](https://docs.trychroma.com/reference/python).

The current Python functional workflow API is marked experimental by Microsoft; upgrades must run the workflow integration tests before deployment. The application keeps agent contracts and business logic independent so the orchestration adapter can move to Microsoft's graph workflow API if functional workflow semantics change.

## Project structure

```text
agents/
  query_agent.py
  retrieval_agent.py
  summary_agent.py
  fact_check_agent.py
  contradiction_agent.py
  writer_agent.py
api/
  main.py  security.py
  routes/{documents,research,reports,health}.py
core/
  schemas.py  state.py  llm_client.py  prompts.py  exceptions.py  structured_logging.py
database/
  models.py  connection.py  repository.py
frontend/
  app.py
  pages/{dashboard,research_library,new_research,live_execution,research_report,research_history}.py
  components/{api_client,citation_viewer}.py
orchestration/research_pipeline.py
rag/{pdf_loader,text_chunker,embedding_service,vector_store,retriever}.py
services/{document_manager,citation_manager,report_generator}.py
scripts/{initialize_db,index_papers,check_llm}.py
data/{papers,chroma_db,temp}/  source uploads, vectors, temporary files (git-ignored)
outputs/reports/                 generated exports (git-ignored)
tests/
  unit/{test_agents,test_citation_manager,test_llm_and_exports,test_pdf_ingestion,
        test_schemas,test_storage_and_auth,test_vector_store}.py
  integration/{test_retrieval_pipeline,test_research_workflow}.py
  security/test_security_boundaries.py
  e2e/test_corpus_to_report.py
.streamlit/config.toml  config.py  requirements.txt  pytest.ini  .env.example  .gitignore  README.md
```

## Key function contracts

| Function | Input → output | Called by / purpose |
|---|---|---|
| `rag.pdf_loader.load_pdf` | bytes/path → `LoadedPaper` with page text + metadata | Upload/index service; validates signature/size before extraction |
| `rag.text_chunker.chunk_pages` | page sequence → `TextChunk[]` with offsets | `DocumentManager.index_pdf`; keeps page citations unambiguous |
| `EmbeddingService.embed_documents` / `embed_query` | text(s) → normalized vectors | Indexing and semantic retrieval; model runs locally |
| `VectorStore.index_paper` / `query` | paper + vectors / query vector → stored original chunks / ranked rows | Chroma persistence and vector lookup by corpus |
| `Retriever.search` | corpus + query + filters → `EvidencePassage[]` | Retrieval Agent; threshold, optional cross-encoder reranking, and source diversity |
| Each `Agent.run` | typed Pydantic request → typed Pydantic result | The workflow calls the specialized agent; each validates provenance at its boundary |
| `ResearchPipeline.run` | `ResearchStartInput` → isolated `ResearchState` | API background task; Microsoft workflow controls order and critic fan-out |
| `CitationManager.validate` | draft report + approved claims + evidence → accepted report or rejection | Writer publishing gate; checks claim wording, verdict, corpus, paper, passage, and page |
| `DocumentManager.index_pdf` / `delete` | upload / document+corpus ID → indexed metadata / deletion status | Document API; handles original PDF and associated vectors |

## Phased implementation

1. Environment and repository setup (current): Python, virtualenv, dependencies, environment template, Git.
2. PDF extraction and page-preserving chunking.
3. Local embeddings, persistent Chroma indexing and retrieval; validate genuine source text.
4. Pydantic messages and scoped shared state.
5. Query Agent.
6. Retrieval Agent integration.
7. Summary Agent.
8. Fact-check Agent.
9. Contradiction Agent.
10. Writer and citation validation.
11. Microsoft Agent Framework workflow with concurrent critics.
12. FastAPI endpoints and background jobs.
13. Streamlit research UI and exports.
14. Security and automated tests.
15. Demonstration data, documentation, and final acceptance review.

## Phase 1 setup

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Set `XAI_API_KEY` and a currently available `XAI_MODEL` in `.env` before live LLM checks. Never commit `.env`. Local embedding model weights download on first use. A live provider check will only be attempted once credentials are configured.

Generate a local API token with `python -c "import secrets; print(secrets.token_urlsafe(32))"`, set it as `APP_API_TOKEN` in `.env`, select the provider model ID available to your key, then run:

```powershell
.\.venv\Scripts\Activate.ps1
python scripts\initialize_db.py
python scripts\check_llm.py
uvicorn api.main:app --reload
```

In another terminal, start the dashboard with `streamlit run frontend\app.py`. The API rejects private requests unless `APP_API_TOKEN` is configured and sent as a Bearer token. The current deployment assumes one local operator; do not expose it as a multi-user internet service without adding authenticated user identities and per-user corpus authorization.

## Demo corpus

These open-access PDFs can be downloaded into a collection named `rag-demo` from the Research Library:

- [Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks (2020)](https://arxiv.org/pdf/2005.11401)
- [Self-RAG: Learning to Retrieve, Generate, and Critique through Self-Reflection (2023)](https://arxiv.org/pdf/2310.11511)
- [RAGChecker: A Fine-grained Framework for Diagnosing Retrieval-Augmented Generation (2024)](https://arxiv.org/pdf/2408.08067)

