import streamlit as st
from frontend.components.api_client import APIClient, APIError


def render():
    st.markdown("""
        <div class="journal-header">
            <span class="journal-meta-tag">Academic Document Repository • Vector Corpus Curation</span>
            <h1 style="margin: 0.35rem 0 0.5rem 0; font-family: 'Crimson Pro', Georgia, serif; color: #0F172A;">
                Corpus Document Repository
            </h1>
            <p class="journal-sub">
                Ingest, manage, and inspect the peer-reviewed literature corpus. PDF documents are validated, parsed page-by-page via PyMuPDF, and embedded using Sentence Transformers without crossing page boundaries.
            </p>
        </div>
    """, unsafe_allow_html=True)

    api = APIClient()

    col_id, col_btn = st.columns([3, 1.2])
    with col_id:
        corpus_id = st.text_input(
            "Active Corpus Identifier",
            value="rag-demo",
            help="Collections define distinct vector search partitions in ChromaDB."
        )
    with col_btn:
        st.markdown("<div style='height: 28px;'></div>", unsafe_allow_html=True)
        if st.button("🔄 Sync Repository", use_container_width=True):
            st.rerun()

    # Upload Section
    with st.container(border=True):
        st.markdown("### 📥 Ingest Peer-Reviewed PDFs")
        st.caption("PDF text is parsed and segmented into discrete passage vectors strictly bounded by page boundaries (350 words, 50 word overlap).")
        
        uploads = st.file_uploader(
            "Upload scientific papers (PDF format, max 25MB each)",
            type=["pdf"],
            accept_multiple_files=True,
            help="PyMuPDF validates file headers and extracts text before vectorization."
        )

        col_u1, _ = st.columns([2, 1])
        with col_u1:
            if st.button("📥 Vectorize & Ingest Uploaded Documents", type="primary", disabled=not uploads, use_container_width=True):
                files = [("files", (f.name, f.getvalue(), "application/pdf")) for f in uploads]
                try:
                    with st.spinner(f"Ingesting and embedding {len(files)} paper(s) into collection '{corpus_id}'…"):
                        result = api.request(
                            "POST",
                            "/api/v1/documents/upload",
                            data={"corpus_id": corpus_id},
                            files=files,
                            timeout=300
                        ).json()
                    st.success(f"✅ Ingestion complete! {len(result)} document(s) successfully indexed into `{corpus_id}`.")
                    st.rerun()
                except APIError as exc:
                    st.error(f"Ingestion failed: {exc}")

    # Indexed Papers List (arXiv Style)
    st.markdown(f"### 📑 Indexed Literature in `{corpus_id}`")
    try:
        docs = api.get_json(f"/api/v1/documents?corpus_id={corpus_id}")
    except APIError as exc:
        st.error(f"Failed to fetch documents: {exc}")
        return

    if not docs:
        st.info(f"No papers currently indexed in collection `{corpus_id}`. Ingest PDFs above or select the default `rag-demo` collection.")
        return

    st.caption(f"Showing {len(docs)} peer-reviewed document(s) available for semantic retrieval.")

    for doc in docs:
        with st.container(border=True):
            col_main, col_actions = st.columns([4, 1.3])
            with col_main:
                st.markdown(f"#### 📄 {doc['title']}")
                authors_str = ", ".join(doc["authors"]) if doc.get("authors") else "Author credentials unavailable"
                st.caption(f"👤 **Authors:** {authors_str} · 📄 **Length:** {doc['page_count']} pages · 📁 **File:** `{doc['filename']}`")
                
                doi_str = f" · DOI: `{doc['doi']}`" if doc.get("doi") else ""
                st.caption(f"Stable Paper ID: `{doc['paper_id']}` · Ingested: {doc.get('upload_date', 'N/A')[:10]}{doi_str}")

                st.markdown(f"<span style='font-size: 0.72rem; font-weight: 700; color: #065F46; background: #ECFDF5; border: 1px solid #A7F3D0; padding: 0.15rem 0.5rem; border-radius: 4px;'>{doc['indexing_status']} IN CHROMADB</span>", unsafe_allow_html=True)

            with col_actions:
                st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
                if st.button("🔄 Re-embed Chunks", key=f"reindex_{doc['document_id']}", use_container_width=True):
                    try:
                        with st.spinner("Re-generating Sentence Transformer embeddings…"):
                            api.request("POST", "/api/v1/documents/index", data={
                                "corpus_id": corpus_id,
                                "document_id": doc["document_id"]
                            }, timeout=300)
                        st.success("Document successfully re-indexed.")
                        st.rerun()
                    except APIError as exc:
                        st.error(str(exc))

                if st.button("🗑️ Remove Paper", key=f"del_{doc['document_id']}", use_container_width=True):
                    try:
                        api.request("DELETE", f"/api/v1/documents/{doc['document_id']}?corpus_id={corpus_id}")
                        st.success("Paper and vector records removed.")
                        st.rerun()
                    except APIError as exc:
                        st.error(str(exc))
