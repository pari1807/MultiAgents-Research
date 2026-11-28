import streamlit as st
from frontend.components.api_client import APIClient, APIError


def render():
    from frontend.navigation import PAGES
    st.markdown("""
        <div class="journal-header">
            <span class="journal-meta-tag">Systematic Review Archives • Audit Registry</span>
            <h1 style="margin: 0.35rem 0 0.5rem 0; font-family: 'Crimson Pro', Georgia, serif; color: #0F172A;">
                Systematic Review Archives
            </h1>
            <p class="journal-sub">
                Historical repository of all initiated research review protocols, critic evaluation records, and final peer-verified synthesis reports.
            </p>
        </div>
    """, unsafe_allow_html=True)

    api = APIClient()
    try:
        records = api.get_json("/api/v1/research")
    except APIError as exc:
        st.error(f"Cannot load audit registry: {exc}")
        return

    if not records:
        st.info("No research review sessions found in archive. Initialize your first synthesis from **Conduct Literature Review**.")
        return

    col_flt, col_cnt = st.columns([3, 1])
    with col_cnt:
        st.markdown(f"<div style='text-align: right; padding-top: 0.5rem;'><span style='color: #64748B; font-weight: 600; font-size: 0.85rem;'>Archived Protocols: {len(records)}</span></div>", unsafe_allow_html=True)

    for record in records:
        status = record["workflow_status"]
        badge_color = {
            "COMPLETED": "#ECFDF5; color: #065F46; border: 1px solid #A7F3D0",
            "RUNNING": "#EFF6FF; color: #1E40AF; border: 1px solid #BFDBFE",
            "QUEUED": "#FFFBEB; color: #92400E; border: 1px solid #FDE68A",
            "FAILED": "#FEF2F2; color: #991B1B; border: 1px solid #FECACA",
        }.get(status, "#F8FAFC; color: #475569")

        with st.container(border=True):
            c_info, c_action = st.columns([4, 1.3])
            with c_info:
                st.markdown(f"#### 🔬 *\"{record['research_question']}\"*")
                st.caption(
                    f"📅 **Initiated:** {record['created_at']} · 📚 **Corpus:** `{record['corpus_id']}` · 🆔 `{record['research_id']}`"
                )
            with c_action:
                st.markdown(
                    f"<div style='text-align: right; margin-bottom: 0.5rem;'><span style='background: {badge_color}; padding: 0.35rem 0.75rem; border-radius: 4px; font-weight: 700; font-size: 0.75rem; letter-spacing: 0.05em;'>{status}</span></div>",
                    unsafe_allow_html=True
                )
                if status == "COMPLETED":
                    if st.button("📑 Read Published Report", key=f"hist_open_{record['research_id']}", type="primary", use_container_width=True):
                        st.session_state.selected_research_id = record["research_id"]
                        st.switch_page(PAGES["report"])
                else:
                    if st.button("⚡ Inspect Telemetry", key=f"hist_exec_{record['research_id']}", use_container_width=True):
                        st.session_state.selected_research_id = record["research_id"]
                        st.switch_page(PAGES["live_execution"])
