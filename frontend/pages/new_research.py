import streamlit as st
from config import get_settings
from frontend.components.api_client import APIClient, APIError

RESEARCH_TOPICS = [
    {
        "title": "Chunking Granularity vs. Hallucination",
        "query": "What are the trade-offs between fixed and semantic chunking in RAG, and how do critic agents reduce hallucination?",
        "tag": "RAG Architectures"
    },
    {
        "title": "Dense vs. Sparse Retrieval Trade-offs",
        "query": "How does dense vector retrieval compare with sparse lexical search regarding factual accuracy and latency in domain-specific QA?",
        "tag": "Information Retrieval"
    },
    {
        "title": "Multi-Agent Dual-Critic Verification",
        "query": "What empirical evidence supports deploying concurrent fact-checking and contradiction critics in automated research synthesis?",
        "tag": "Agent Frameworks"
    },
]


def render():
    settings = get_settings()
    provider_name = settings.llm_provider.upper()
    model_name = getattr(settings, f"{settings.llm_provider}_model", "default") or "default"

    # Academic Header
    st.markdown("""
        <div class="journal-header">
            <span class="journal-meta-tag">Systematic Review Protocol Initialization</span>
            <h1 style="margin: 0.35rem 0 0.5rem 0; font-family: 'Crimson Pro', Georgia, serif; color: #0F172A;">
                Formulate Literature Review Inquiry
            </h1>
            <p class="journal-sub">
                Enter an academic research question, hypothesis, or comparative investigation. The <strong>Query Agent</strong> will deconstruct your inquiry into typed search vectors, retrieving only authentic passages with stable page numbers.
            </p>
        </div>
    """, unsafe_allow_html=True)

    api = APIClient()
    try:
        documents = api.get_json("/api/v1/documents")
    except APIError as exc:
        st.error(f"Cannot reach backend server: {exc}")
        st.caption("Ensure backend is started: `uvicorn api.main:app --reload`")
        return

    corpora = sorted({doc["corpus_id"] for doc in documents})
    if not corpora:
        st.warning("⚠️ No document collections found. Please navigate to the **Corpus Document Repository** to upload papers first.")
        return

    # Topic Filter Cards (Elicit / Consensus style)
    st.markdown("#### 💡 Curated Research Inquiries (Click to pre-fill):")
    cols = st.columns(len(RESEARCH_TOPICS))
    for idx, item in enumerate(RESEARCH_TOPICS):
        with cols[idx]:
            with st.container(border=True):
                st.markdown(f"<span style='font-size: 0.72rem; font-weight: 700; color: #1E3A5F; background: #E9EEF5; padding: 0.15rem 0.5rem; border-radius: 4px;'>{item['tag']}</span>", unsafe_allow_html=True)
                st.markdown(f"**{item['title']}**")
                if st.button("Use Topic →", key=f"topic_btn_{idx}", use_container_width=True):
                    st.session_state["research_question_input"] = item["query"]
                    st.rerun()

    current_val = st.session_state.get("research_question_input", "")

    st.markdown("<br>", unsafe_allow_html=True)

    # Main Inquiry Formulation Form
    with st.container(border=True):
        st.markdown("### 📝 Research Inquiry Specification")

        question = st.text_area(
            "Primary Research Question or Hypothesis *",
            value=current_val,
            placeholder="e.g. What empirical evidence demonstrates the impact of chunk size on citation hallucination in retrieval-augmented generation?",
            height=130,
            help="Formulate a specific, falsifiable scientific question to guide multi-angle evidence retrieval."
        )

        char_count = len(question.strip())
        col_c1, col_c2 = st.columns([3, 1])
        with col_c1:
            if 0 < char_count < 8:
                st.caption(f"⚠️ Input length: {char_count}/8 characters (minimum 8 required by protocol).")
            elif char_count >= 8:
                st.caption(f"✅ Input length: {char_count} characters.")
        with col_c2:
            st.caption(f"🤖 Engine: `{provider_name}` (`{model_name}`)")

        st.markdown("<hr style='margin: 1rem 0; border: none; border-top: 1px solid #E2E8F0;'>", unsafe_allow_html=True)

        st.markdown("#### ⚙️ Protocol Scope & Parameters")
        p_col1, p_col2 = st.columns(2)
        with p_col1:
            default_corpus_idx = corpora.index("rag-demo") if "rag-demo" in corpora else 0
            corpus = st.selectbox(
                "Target Paper Corpus *",
                corpora,
                index=default_corpus_idx,
                help="The review will be mathematically constrained to search ONLY papers indexed in this collection."
            )
            subqueries = st.slider(
                "Query Deconstruction Breadth",
                min_value=2,
                max_value=10,
                value=5,
                help="Number of typed sub-queries the Query Agent will synthesize for comprehensive thematic coverage."
            )

        with p_col2:
            domain = st.text_input(
                "Academic Discipline / Domain (Optional)",
                placeholder="e.g. Natural Language Processing, Artificial Intelligence",
                help="Provides domain context for query disambiguation."
            )
            time_period = st.text_input(
                "Temporal Horizon (Optional)",
                placeholder="e.g. 2020–2025",
                help="Restricts thematic scope to specific publication years."
            )

        st.markdown("<br>", unsafe_allow_html=True)
        submitted = st.button("🚀 Initialize Multi-Agent Research Protocol", type="primary", use_container_width=True)

    # Submission & Client-side Validation
    if submitted:
        trimmed = question.strip()
        if not trimmed:
            st.error("❌ Research question cannot be blank. Please enter a valid academic inquiry.")
            return
        if len(trimmed) < 8:
            st.error(f"❌ Research question is too brief ({len(trimmed)} chars). Minimum 8 characters required.")
            return

        with st.spinner("Submitting review protocol to agent orchestrator…"):
            try:
                record = api.request("POST", "/api/v1/research/start", json={
                    "research_question": trimmed,
                    "corpus_id": corpus,
                    "max_subqueries": subqueries,
                    "domain": domain or None,
                    "time_period": time_period or None,
                }).json()

                st.session_state.selected_research_id = record["research_id"]
                st.session_state["research_question_input"] = ""
                st.success(f"🎉 Research protocol initialized! Session ID: `{record['research_id']}`")
                st.markdown("""
                    <div style="background: #F0FDF4; border: 1px solid #BBF7D0; padding: 1.1rem 1.4rem; border-radius: 6px; margin-top: 1rem;">
                        <h4 style="margin: 0 0 0.35rem 0; color: #166534; font-family: 'Crimson Pro', serif;">Protocol Executing in Background</h4>
                        <p style="margin: 0; color: #15803D; font-size: 0.95rem;">
                            Navigate to <strong>Agent Execution Telemetry</strong> to observe the 6 specialized agents plan, retrieve, summarize, critique, and validate claims.
                        </p>
                    </div>
                """, unsafe_allow_html=True)
            except APIError as exc:
                st.error(f"Protocol initialization failed: {exc}")
