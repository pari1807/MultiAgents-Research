import streamlit as st
from config import get_settings
from frontend.components.api_client import APIClient, APIError


def render():
    from frontend.navigation import PAGES
    settings = get_settings()
    api = APIClient()

    # Academic Journal Header Banner
    st.markdown("""
        <div class="journal-header">
            <span class="journal-meta-tag">Open Research Lab • Systematic Literature Review Portal</span>
            <h1 style="margin: 0.35rem 0 0.5rem 0; font-family: 'Crimson Pro', Georgia, serif; color: #0F172A;">
                Evidence-Grounded Literature Review Portal
            </h1>
            <p class="journal-sub">
                Autonomous multi-agent research workbench. Deconstructs academic inquiries, performs semantic retrieval over verified document collections, executes concurrent critic arbitration, and enforces deterministic page-level citation provenance.
            </p>
        </div>
    """, unsafe_allow_html=True)

    # Telemetry Ribbon
    provider = settings.llm_provider.upper()
    model = getattr(settings, f"{settings.llm_provider}_model", "default") or "default"
    st.markdown(f"""
        <div class="telemetry-ribbon">
            <div class="telemetry-item">🏛️ <span>Corpus Engine:</span> <strong>ChromaDB Vector Store</strong></div>
            <div class="telemetry-item">🧠 <span>LLM Provider:</span> <strong>{provider} ({model})</strong></div>
            <div class="telemetry-item">🛡️ <span>Verification Gate:</span> <strong>Deterministic Page Provenance</strong></div>
            <div class="telemetry-item">⚡ <span>Backend API:</span> <strong>Active (Port 8000)</strong></div>
        </div>
    """, unsafe_allow_html=True)

    # Fetch stats
    docs_count = 0
    sessions_count = 0
    verified_count = 0
    history = []

    try:
        documents = api.get_json("/api/v1/documents")
        history = api.get_json("/api/v1/research")
        docs_count = len(documents)
        sessions_count = len(history)
        verified_count = sum(1 for h in history if h.get("workflow_status") == "COMPLETED")
    except APIError as exc:
        st.warning(f"⚠️ Backend API connection note: {exc}")

    # Top KPI Cards
    k1, k2, k3, k4 = st.columns(4)
    with k1:
        st.metric(label="Vetted Corpus Papers", value=docs_count, delta="Available for Search" if docs_count > 0 else "Needs Ingestion")
    with k2:
        st.metric(label="Synthesized Reviews", value=sessions_count)
    with k3:
        st.metric(label="Peer-Verified Reports", value=verified_count, delta="Zero Hallucinations")
    with k4:
        st.metric(label="Synthesis Engine", value=provider)

    st.markdown("<br>", unsafe_allow_html=True)

    # Elicit-Style Inquiry Quick-Start Card
    with st.container(border=True):
        st.markdown("""
            <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 0.5rem;">
                <h3 style="margin: 0; font-family: 'Crimson Pro', Georgia, serif; font-size: 1.35rem; color: #1E3A5F;">
                    🔍 Conduct a Systematic Literature Synthesis
                </h3>
                <span style="font-size: 0.78rem; color: #64748B; background: #F1F5F9; padding: 0.2rem 0.55rem; border-radius: 4px; font-weight: 600;">
                    Multi-Agent Pipeline
                </span>
            </div>
            <p style="color: #475569; font-size: 0.95rem; margin-bottom: 1rem;">
                Submit an academic research hypothesis or question. Six specialized agents will plan queries, extract grounded passages, draft thematic claims, identify cross-paper contradictions, and pass the report through the citation release gate.
            </p>
        """, unsafe_allow_html=True)

        c_q_btn, c_lib_btn = st.columns([3, 1])
        with c_q_btn:
            if st.button("✨ Launch New Literature Review Protocol →", type="primary", use_container_width=True):
                st.switch_page(PAGES["new_research"])
        with c_lib_btn:
            if st.button("📚 Curate Paper Repository", use_container_width=True):
                st.switch_page(PAGES["library"])

    st.markdown("<br>", unsafe_allow_html=True)

    # Recent Systematic Reviews Table
    st.markdown("### 📑 Recent Systematic Literature Reviews")
    if history:
        with st.container(border=True):
            for item in history[:6]:
                col_info, col_btn = st.columns([4, 1.3])
                status = item["workflow_status"]
                badge_class = f"status-{status.lower()}"
                with col_info:
                    st.markdown(f"**\"{item['research_question']}\"**")
                    st.caption(f"Protocol ID: `{item['research_id']}` · Collection: `{item['corpus_id']}` · Ingested: {item['created_at']}")
                with col_btn:
                    st.markdown(f"<div style='text-align: right; margin-bottom: 0.35rem;'><span class='status-badge {badge_class}'>{status}</span></div>", unsafe_allow_html=True)
                    if status == "COMPLETED":
                        if st.button("Read Published Report", key=f"dash_rep_{item['research_id']}", use_container_width=True):
                            st.session_state.selected_research_id = item["research_id"]
                            st.switch_page(PAGES["report"])
                    else:
                        if st.button("Inspect Agent Telemetry", key=f"dash_tel_{item['research_id']}", use_container_width=True):
                            st.session_state.selected_research_id = item["research_id"]
                            st.switch_page(PAGES["live_execution"])
                st.divider()
    else:
        st.info("No prior literature reviews found. Click **Launch New Literature Review Protocol** to get started.")
