import streamlit as st


def show_passage(api, research_id: str, passage_id: str, label: str):
    if st.button(f"🔎 {label}", key=f"citation-{research_id}-{passage_id}-{label}"):
        evidence = api.get_json(f"/api/v1/research/{research_id}/evidence")
        passage = next((item for item in evidence if item["passage_id"] == passage_id), None)
        if passage:
            with st.container(border=True):
                authors = ", ".join(passage.get("authors", [])) if passage.get("authors") else "Authors unavailable"
                st.markdown(f"""
                    <div style="background: #F8FAFC; border-left: 3px solid #1E3A5F; padding: 0.9rem 1.2rem; border-radius: 0 6px 6px 0; margin-bottom: 0.75rem;">
                        <h4 style="margin: 0 0 0.25rem 0; font-family: 'Crimson Pro', Georgia, serif; font-size: 1.15rem; color: #1E3A5F;">
                            📄 {passage['paper_title']}
                        </h4>
                        <div style="font-size: 0.8rem; color: #64748B;">
                            <strong>File:</strong> <code>{passage['file_name']}</code> · <strong>Page:</strong> {passage['page_number']} · <strong>Authors:</strong> {authors}
                        </div>
                    </div>
                """, unsafe_allow_html=True)
                st.markdown(f"> *\"{passage['text']}\"*")
                st.caption(f"Stable Passage ID: `{passage['passage_id']}` · Chunk: {passage.get('chunk_index', 0)}")
        else:
            st.warning("The cited passage is not present in the current research evidence record.")
