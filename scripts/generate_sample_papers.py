"""Generate realistic sample academic papers for testing the literature review pipeline."""

from pathlib import Path
import pymupdf

OUTPUT_DIR = Path("data/papers")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


def build_paper_1():
    doc = pymupdf.open()

    # Page 1: Title, Abstract, Introduction
    p1 = doc.new_page()
    p1.insert_text((50, 60), "Retrieval-Augmented Generation: Architectures, Evaluation, and Failure Modes", fontsize=15)
    p1.insert_text((50, 85), "Authors: Alice Chen, Brian Smith, Clara Davis (2023)", fontsize=10)
    p1.insert_text((50, 105), "DOI: 10.1000/rag.2023.01", fontsize=9)
    
    body_p1 = (
        "Abstract\n\n"
        "Retrieval-Augmented Generation (RAG) integrates non-parametric external corpus memory with parametric neural "
        "language models to mitigate hallucination and improve factual accuracy in specialized domains. In this work, "
        "we systematically evaluate dense vector retrieval versus sparse lexical search across open-domain academic questions.\n\n"
        "1. Introduction\n\n"
        "Large language models often suffer from factual hallucinations when answering domain-specific research questions. "
        "RAG architectures address this limitation by retrieving relevant document passages at query time and presenting them "
        "in the model prompt context. Our experiments demonstrate that dense embeddings using pre-trained sentence encoders "
        "outperform BM25 lexical matching by 18% in top-5 retrieval accuracy across technical domains. "
        "However, multi-document synthesis introduces novel challenges in citation attribution and passage boundary alignment."
    )
    p1.insert_textbox(pymupdf.Rect(50, 130, 550, 720), body_p1, fontsize=10)

    # Page 2: Chunking and Latency
    p2 = doc.new_page()
    p2.insert_text((50, 60), "Chen et al. (2023) — Chunking Strategies and Computational Overhead", fontsize=11)
    body_p2 = (
        "2. Chunking Granularity and Retrieval Precision\n\n"
        "We investigated passage segmentation strategies ranging from 128 words to 512 words. Our empirical results "
        "show that a fixed chunk size of 256 tokens with 32-token overlap achieves the highest precision in evidence retrieval, "
        "maximizing the signal-to-noise ratio in top-ranked passages. Chunk sizes exceeding 400 words suffer from context dilation, "
        "diluting the query-passage cosine similarity score.\n\n"
        "3. Computational Trade-offs\n\n"
        "The primary cost of retrieval augmentation is computational latency. Dense retrieval via local vector similarity lookup "
        "adds an average of 120 milliseconds per query on standard GPU hardware, representing a 25% overhead compared to direct "
        "zero-shot generation. Vector database indexing requires roughly 4.2 seconds per 20-page scientific document during ingest."
    )
    p2.insert_textbox(pymupdf.Rect(50, 90, 550, 720), body_p2, fontsize=10)

    # Page 3: Hallucination Reduction and Error Analysis
    p3 = doc.new_page()
    p3.insert_text((50, 60), "Chen et al. (2023) — Hallucination Reduction and Failure Modes", fontsize=11)
    body_p3 = (
        "4. Hallucination Reduction\n\n"
        "Across 1,200 benchmark academic questions, grounding generations in retrieved passages reduced the ungrounded "
        "hallucination rate from 28.4% in unaugmented models down to 6.2% when top-3 retrieved passages contained direct evidence. "
        "Strict verification of claim-to-passage provenance is essential because human evaluators found that 14% of synthesis "
        "errors stemmed from noisy or irrelevant top-k retrieved passages that misled the generator.\n\n"
        "5. Conclusion\n\n"
        "Dense retrieval significantly bolsters factual precision in literature synthesis, but automated fact-checking and "
        "rigorous claim attribution remain mandatory to prevent subtle synthesis errors."
    )
    p3.insert_textbox(pymupdf.Rect(50, 90, 550, 720), body_p3, fontsize=10)

    path = OUTPUT_DIR / "RAG_Architectures_and_Evaluation.pdf"
    doc.save(str(path))
    doc.close()
    print(f"Generated: {path}")


def build_paper_2():
    doc = pymupdf.open()

    # Page 1: Title, Abstract, Adaptive RAG
    p1 = doc.new_page()
    p1.insert_text((50, 60), "Adaptive Critique and Self-Reflection in Retrieval-Augmented NLP", fontsize=15)
    p1.insert_text((50, 85), "Authors: Daniel Evans, Frank Zhao, Grace Hopper (2024)", fontsize=10)
    p1.insert_text((50, 105), "DOI: 10.1000/selfrag.2024.05", fontsize=9)
    
    body_p1 = (
        "Abstract\n\n"
        "Standard retrieval-augmented generation blindly retrieves passages for every query, frequently retrieving irrelevant "
        "or contradictory evidence. We propose an adaptive multi-agent framework featuring dynamic retrieval decisions and "
        "concurrent critic verification.\n\n"
        "1. Dynamic Retrieval and Computational Efficiency\n\n"
        "Unlike static RAG systems that query the vector store on every user prompt, our adaptive framework determines "
        "whether retrieval is necessary based on question complexity. In benchmarks across academic survey tasks, selective "
        "retrieval reduced unnecessary retrieval operations by 42%, decreasing total pipeline computation while preserving accuracy."
    )
    p1.insert_textbox(pymupdf.Rect(50, 130, 550, 720), body_p1, fontsize=10)

    # Page 2: Chunking Contradiction and Critic Mechanisms
    p2 = doc.new_page()
    p2.insert_text((50, 60), "Evans et al. (2024) — Semantic Chunking vs. Fixed Boundaries", fontsize=11)
    body_p2 = (
        "2. Chunking: Empirical Comparison with Chen et al. (2023)\n\n"
        "Prior work by Chen et al. (2023) argued that fixed 256-token chunking represents the optimal strategy for academic RAG. "
        "However, our experiments reveal that fixed chunking arbitrarily fragments technical definitions and equations. "
        "We find that dynamic semantic chunking based on paragraph boundaries outperforms fixed 256-token chunking by 11% "
        "in downstream factual correctness on complex scientific papers.\n\n"
        "3. Concurrent Critic Agents\n\n"
        "To safeguard against hallucinated citations, our framework deploys two parallel critic agents: an evidence fact-checker "
        "and a contradiction detector. The fact-checker verifies whether each atomic claim is strictly entailed by the referenced "
        "passage IDs, while the contradiction detector identifies unresolved conflicts across differing authors."
    )
    p2.insert_textbox(pymupdf.Rect(50, 90, 550, 720), body_p2, fontsize=10)

    # Page 3: Findings and Reliability
    p3 = doc.new_page()
    p3.insert_text((50, 60), "Evans et al. (2024) — Citation Reliability and Results", fontsize=11)
    body_p3 = (
        "4. Deterministic Citation Validation\n\n"
        "In our evaluation, the dual-critic architecture identified and filtered out 94% of unsupported claims before final "
        "report rendering. By enforcing passage-level provenance where every sentence must cite an immutable passage ID, "
        "false attribution errors dropped to near zero.\n\n"
        "5. Conclusion\n\n"
        "Combining adaptive retrieval, paragraph-level semantic chunking, and dual-critic verification creates a reliable, "
        "evidence-grounded academic research review pipeline."
    )
    p3.insert_textbox(pymupdf.Rect(50, 90, 550, 720), body_p3, fontsize=10)

    path = OUTPUT_DIR / "Adaptive_Critique_and_Self_RAG.pdf"
    doc.save(str(path))
    doc.close()
    print(f"Generated: {path}")


if __name__ == "__main__":
    build_paper_1()
    build_paper_2()
