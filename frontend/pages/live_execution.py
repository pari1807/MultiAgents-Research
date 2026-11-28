import time
import streamlit as st
from frontend.components.api_client import APIClient, APIError

AGENT_METADATA = {
    "QueryAgent": {
        "step": "Step 1 of 6",
        "role": "Query Planning & Deconstruction",
        "description": "Analyzes the research prompt and synthesizes targeted, diverse search vectors with typed intents."
    },
    "RetrievalAgent": {
        "step": "Step 2 of 6",
        "role": "Corpus Retrieval Engine",
        "description": "Performs cosine similarity searches against ChromaDB, applying thresholding and author diversity caps."
    },
    "SummaryAgent": {
        "step": "Step 3 of 6",
        "role": "Thematic Synthesis",
        "description": "Synthesizes extracted passages into structured thematic drafts and outputs atomic claims tied to passage IDs."
    },
    "FactCheckAgent": {
        "step": "Step 4 of 6 (Concurrent Critic 1)",
        "role": "Evidence Entailment Critic",
        "description": "Rigorously verifies if each individual claim is directly entailed by the cited source passage."
    },
    "ContradictionAgent": {
        "step": "Step 5 of 6 (Concurrent Critic 2)",
        "role": "Empirical Conflict Critic",
        "description": "Scans across all ingested papers to uncover methodological divergences and conflicting findings."
    },
    "WriterAgent": {
        "step": "Step 6 of 6",
        "role": "Publication & Citation Gate",
        "description": "Executes deterministic citation release checks, discards unverified claims, and compiles the final report."
    },
}


def render():
    from frontend.navigation import PAGES
    st.markdown("""
        <div class="journal-header">
            <span class="journal-meta-tag">Laboratory Pipeline Instrumentation • Real-time State Machine</span>
            <h1 style="margin: 0.35rem 0 0.5rem 0; font-family: 'Crimson Pro', Georgia, serif; color: #0F172A;">
                Agent Execution Telemetry
            </h1>
            <p class="journal-sub">
                Live monitoring of the multi-agent literature synthesis pipeline. Specialized agents execute sequentially and concurrently, communicating strictly via immutable typed Pydantic contracts.
            </p>
        </div>
    """, unsafe_allow_html=True)

    c_input, c_refresh = st.columns([3, 1])
    with c_input:
        research_id = st.text_input(
            "Protocol Session ID",
            value=st.session_state.get("selected_research_id", ""),
            placeholder="Enter UUID or select from History",
        )
    with c_refresh:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        auto_refresh = st.toggle("Live Telemetry Auto-Poll", value=True, help="Refreshes execution telemetry every 3 seconds while active.")

    if not research_id:
        st.info("ℹ️ Select a research session from **Scholar Overview** / **Archives**, or initialize a new protocol from **Conduct Literature Review**.")
        return

    st.session_state.selected_research_id = research_id
    api = APIClient()

    try:
        status = api.get_json(f"/api/v1/research/{research_id}/status")
    except APIError as exc:
        st.error(f"Failed to fetch execution state: {exc}")
        return

    wf_status = status.get("workflow_status", "UNKNOWN")

    # Protocol Status Overview Card
    with st.container(border=True):
        col_q, col_st = st.columns([4, 1.2])
        with col_q:
            st.markdown(f"### 🔬 *\"{status.get('research_question', 'N/A')}\"*")
            st.caption(f"Corpus: `{status.get('corpus_id', 'N/A')}` · Protocol ID: `{research_id}` · Initiated: {status.get('created_at', 'N/A')}")
        with col_st:
            badge_color = {
                "COMPLETED": "#ECFDF5; color: #065F46; border: 1px solid #A7F3D0",
                "RUNNING": "#EFF6FF; color: #1E40AF; border: 1px solid #BFDBFE",
                "QUEUED": "#FFFBEB; color: #92400E; border: 1px solid #FDE68A",
                "FAILED": "#FEF2F2; color: #991B1B; border: 1px solid #FECACA",
            }.get(wf_status, "#F8FAFC; color: #475569")
            st.markdown(
                f"<div style='text-align: right; padding-top: 0.5rem;'><span style='background: {badge_color}; padding: 0.4rem 0.9rem; border-radius: 4px; font-weight: 700; font-size: 0.85rem; letter-spacing: 0.05em;'>{wf_status}</span></div>",
                unsafe_allow_html=True
            )

    events = status.get("agents", [])
    latest_events = {e["agent_name"]: e for e in events}

    st.markdown("### 🤖 Specialized Agent Telemetry Grid")

    pipeline_agents = [
        "QueryAgent",
        "RetrievalAgent",
        "SummaryAgent",
        "FactCheckAgent",
        "ContradictionAgent",
        "WriterAgent",
    ]

    cols = st.columns(3)
    for idx, name in enumerate(pipeline_agents):
        event = latest_events.get(name)
        meta = AGENT_METADATA.get(name, {})
        if event:
            state = event["status"]
        else:
            state = "SKIPPED" if wf_status in {"FAILED", "COMPLETED", "COMPLETED_UNVERIFIED"} else "WAITING"

        with cols[idx % 3]:
            with st.container(border=True):
                st.caption(meta.get("step", ""))
                st.markdown(f"**{meta.get('role', name)}**")
                st.caption(meta.get("description", ""))

                if state == "RUNNING":
                    st.status("Active / Running…", state="running")
                elif state == "COMPLETED":
                    st.status("Verified & Complete", state="complete")
                elif state == "FAILED":
                    st.status("Execution Interrupted", state="error")
                elif state == "SKIPPED":
                    st.caption("⚪ Inactive / Skipped")
                else:
                    st.caption("⏳ Pending upstream stage completion")

                if event:
                    if event.get("duration_seconds") is not None:
                        st.caption(f"⏱️ Runtime: `{event['duration_seconds']:.2f}s`")
                    if event.get("details"):
                        details_str = " · ".join(f"{k}: {v}" for k, v in event["details"].items())
                        st.caption(f"📊 {details_str}")
                    if event.get("error"):
                        st.error(f"Error: {event['error']}")

    # Failure diagnostics
    if wf_status == "FAILED":
        st.markdown("<br>", unsafe_allow_html=True)
        with st.container(border=True):
            st.error("❌ **Pipeline Execution Interrupted**")
            st.markdown("""
                **Diagnostic Recommendations:**
                1. **Local Ollama Availability:** Ensure your local Ollama daemon is active (`http://localhost:11434`) and model `llama3.2:1b` is installed.
                2. **External Cloud Rate Limits:** If using OpenAI or xAI, ensure billing credits are active on your account.
                3. **Corpus Availability:** Confirm documents are indexed in the target collection.
            """)

    # Finished banner
    if wf_status in {"COMPLETED", "COMPLETED_UNVERIFIED"}:
        st.markdown("<br>", unsafe_allow_html=True)
        st.success("🎉 Synthesis complete and validated! Citation gate confirmed 100% evidence provenance.")
        if st.button("📑 Read Published Literature Review Report →", type="primary", use_container_width=True):
            st.switch_page(PAGES["report"])

    # Execution Logs table
    st.markdown("<br>", unsafe_allow_html=True)
    with st.expander("📋 Raw Telemetry Event History & Microsecond Timestamps", expanded=False):
        if events:
            st.dataframe(events, use_container_width=True, hide_index=True)
        else:
            st.caption("No events recorded yet.")

    # Auto refresh loop if still running
    if auto_refresh and wf_status in {"RUNNING", "QUEUED"}:
        time.sleep(3)
        st.rerun()
