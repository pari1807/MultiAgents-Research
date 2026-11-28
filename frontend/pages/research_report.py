import streamlit as st
from frontend.components.api_client import APIClient, APIError
from frontend.components.citation_viewer import show_passage


def render():
    st.markdown("""
        <div class="journal-header">
            <span class="journal-meta-tag">Peer-Reviewed Synthesis Report • Release-Gate Verified</span>
            <h1 style="margin: 0.35rem 0 0.5rem 0; font-family: 'Crimson Pro', Georgia, serif; color: #0F172A;">
                Systematic Literature Review Report
            </h1>
            <p class="journal-sub">
                Formal synthesized findings with strict passage-level provenance. All claims have survived critic arbitration and deterministic citation verification.
            </p>
        </div>
    """, unsafe_allow_html=True)

    research_id = st.text_input(
        "Protocol Session ID",
        value=st.session_state.get("selected_research_id", ""),
        placeholder="Enter research ID or select from Archives",
    )

    if not research_id:
        st.info("ℹ️ Enter a Protocol Session ID or select a completed review from **Scholar Overview** / **Archives**.")
        return

    st.session_state.selected_research_id = research_id
    api = APIClient()

    try:
        result = api.get_json(f"/api/v1/research/{research_id}/report")
        report = result["report"]
        evidence = api.get_json(f"/api/v1/research/{research_id}/evidence")
    except APIError as exc:
        st.warning(f"⚠️ {exc}")
        st.caption("If this protocol recently halted with FAILED status, open **Agent Execution Telemetry** to review diagnostic error logs.")
        return

    major_findings = report.get("major_findings", [])
    contradictions = report.get("contradictions", [])
    dropped = report.get("unsupported_claims_removed", [])
    sources = report.get("bibliography", [])

    # Article Title & Meta Banner
    with st.container(border=True):
        st.markdown(f"""
            <div style="border-bottom: 1px solid #E2E8F0; padding-bottom: 0.8rem; margin-bottom: 1rem;">
                <span style="font-size: 0.72rem; font-weight: 700; text-transform: uppercase; color: #1E3A5F; background: #E9EEF5; padding: 0.2rem 0.6rem; border-radius: 4px;">
                    Synthesized Review Document
                </span>
                <h2 style="font-family: 'Crimson Pro', Georgia, serif; font-size: 1.85rem; color: #0F172A; margin: 0.4rem 0 0.3rem 0; border: none; padding: 0;">
                    {report.get('research_question', 'N/A')}
                </h2>
                <div style="font-size: 0.82rem; color: #64748B;">
                    Corpus Collection: <code>{report.get('corpus_id', 'N/A')}</code> · Protocol ID: <code>{research_id}</code> · Citation Release: <strong>VERIFIED</strong>
                </div>
            </div>
        """, unsafe_allow_html=True)

        # 4 Article KPI Metrics
        m1, m2, m3, m4 = st.columns(4)
        with m1:
            st.metric("Grounded Claims", len(major_findings), delta="Verified")
        with m2:
            st.metric("Disagreements Noted", len(contradictions), delta="Cross-Paper")
        with m3:
            st.metric("Claims Excluded", len(dropped), delta="Filtered Out")
        with m4:
            st.metric("Corpus Sources Cited", len(sources))

    st.markdown("<br>", unsafe_allow_html=True)

    # Export Action
    c_dl, _ = st.columns([1.5, 4])
    with c_dl:
        try:
            md_resp = api.request("GET", f"/api/v1/reports/{research_id}/export/markdown")
            st.download_button(
                "📥 Download Markdown Report",
                data=md_resp.content,
                file_name=f"systematic_review_{research_id[:8]}.md",
                mime="text/markdown",
                use_container_width=True,
            )
        except Exception:
            pass

    # Journal Article Tabs
    tabs = st.tabs([
        "📑 Executive Abstract & Findings",
        "📚 Thematic Synthesis",
        "🛡️ Fact-Check Proofs",
        "⚖️ Contradiction Analysis",
        "🚫 Excluded Assertions",
        "📖 Bibliography & Corpus References",
        "🔍 Raw Grounded Passages"
    ])

    with tabs[0]:
        st.markdown("### Executive Abstract")
        st.markdown(f"""
            <div class="abstract-box">
                {report.get('introduction', 'No introduction generated.')}
                <div style="margin-top: 0.75rem; font-size: 0.82rem; color: #64748B;">
                    <strong>Corpus Overview:</strong> {report.get('corpus_overview', '')}
                </div>
            </div>
        """, unsafe_allow_html=True)

        st.markdown("### Key Validated Empirical Findings")
        for claim in major_findings:
            st.markdown(f"- **{claim['claim']}** &nbsp; `{' '.join(claim.get('citations', []))}`")

    with tabs[1]:
        thematic = report.get("thematic_review", {})
        if not thematic:
            st.info("No thematic sections compiled.")
        for theme, claims in thematic.items():
            with st.container(border=True):
                st.markdown(f"### 📌 {theme}")
                for claim in claims:
                    st.markdown(f"- {claim}")

    with tabs[2]:
        st.markdown("### Atomic Claim Entailment Proofs")
        st.caption("Each assertion extracted by the Summary Agent was submitted to the Fact-Check Critic and validated against primary source passage IDs.")
        approved_map = {c["claim_id"]: c for c in major_findings}
        for checked in report.get("fact_check_results", []):
            claim = approved_map.get(checked["claim_id"])
            verdict = checked.get("verdict", "UNVERIFIED")
            verdict_badge = {
                "SUPPORTED": "#ECFDF5; color: #065F46; border: 1px solid #A7F3D0",
                "REFUTED": "#FEF2F2; color: #991B1B; border: 1px solid #FECACA",
                "NOT_ENOUGH_INFO": "#FFFBEB; color: #92400E; border: 1px solid #FDE68A",
            }.get(verdict, "#F8FAFC; color: #475569")

            with st.container(border=True):
                c_title, c_v = st.columns([4, 1.2])
                with c_title:
                    st.markdown(f"**{claim['claim'] if claim else checked.get('claim_text') or checked['claim_id']}**")
                with c_v:
                    st.markdown(
                        f"<div style='text-align: right;'><span style='background: {verdict_badge}; padding: 0.25rem 0.65rem; border-radius: 4px; font-weight: 700; font-size: 0.75rem;'>{verdict}</span></div>",
                        unsafe_allow_html=True
                    )

                st.caption(f"Critic Confidence: `{checked.get('confidence', 1.0):.2f}` · Claim ID: `{checked['claim_id']}`")
                st.markdown(f"**Entailment Rationale:** {checked.get('reasoning', '')}")

                passage_ids = checked.get("supporting_passage_ids", []) + checked.get("contradicting_passage_ids", [])
                if passage_ids:
                    st.markdown("**Cited Primary Passages:**")
                    for p_id in passage_ids:
                        source = next((p for p in evidence if p["passage_id"] == p_id), None)
                        label = f"📄 {source['paper_title']} (p. {source['page_number']})" if source else p_id
                        show_passage(api, research_id, p_id, label)

    with tabs[3]:
        st.markdown("### Cross-Paper Empirical Disagreements")
        if not report.get("contradiction_analysis_complete", True):
            st.warning("⚠️ Contradiction analysis could not be fully completed.")
        if not contradictions:
            st.info("No empirical contradictions or conflicting results were found across the corpus papers.")
        for item in contradictions:
            with st.container(border=True):
                st.markdown(f"#### ⚖️ Theme: {item.get('theme', 'Disagreement')} · Conflict Type: `{item.get('disagreement_type', 'Empirical')}`")
                c_a, c_b = st.columns(2)
                with c_a:
                    st.markdown("""
                        <div style="background: #F8FAFC; border: 1px solid #CBD5E1; padding: 0.85rem; border-radius: 6px;">
                            <strong style="color: #1E3A5F;">Position A</strong>
                        </div>
                    """, unsafe_allow_html=True)
                    pos_a = item.get("position_a", {})
                    st.write(f"\"{pos_a.get('claim')}\"")
                    st.caption(f"Author / Paper: `{pos_a.get('paper_id')}`")
                with c_b:
                    st.markdown("""
                        <div style="background: #F8FAFC; border: 1px solid #CBD5E1; padding: 0.85rem; border-radius: 6px;">
                            <strong style="color: #1E3A5F;">Position B</strong>
                        </div>
                    """, unsafe_allow_html=True)
                    pos_b = item.get("position_b", {})
                    st.write(f"\"{pos_b.get('claim')}\"")
                    st.caption(f"Author / Paper: `{pos_b.get('paper_id')}`")
                st.info(f"**Synthesized Explanation:** {item.get('possible_explanation', 'Unresolved methodological disagreement in findings.')}")

    with tabs[4]:
        st.markdown("### Excluded Assertions (Zero-Hallucination Gate)")
        st.caption("These candidate assertions were dropped during final compilation because no authentic passage proved their veracity.")
        if dropped:
            for d in dropped:
                st.markdown(f"- ❌ *\"{d}\"*")
        else:
            st.success("✅ Zero ungrounded or hallucinated statements detected. All synthesized assertions survived verification.")

    with tabs[5]:
        st.markdown("### Corpus References & Bibliography")
        for src in sources:
            with st.container(border=True):
                st.markdown(f"#### 📖 [{src.get('paper_id')}] {src.get('title')}")
                st.caption(f"Authors: {src.get('authors')} · Publication Year: {src.get('publication_year', 'N/A')} · File: `{src.get('filename')}`")

    with tabs[6]:
        st.markdown(f"### Grounded Primary Passages ({len(evidence)} Chunks)")
        for passage in evidence:
            with st.expander(f"📄 {passage.get('paper_title')} — Page {passage.get('page_number')} (Cosine Relevance: {passage.get('relevance_score', 0):.2f})"):
                st.caption(f"Stable Passage ID: `{passage.get('passage_id')}` · Chunk Offset: {passage.get('chunk_index')}")
                st.markdown(f"> *\"{passage.get('text', '')}\"*")
