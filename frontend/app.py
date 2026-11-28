import sys
from pathlib import Path

# Ensure project root is in sys.path so 'frontend' and 'config' can be imported
ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

import streamlit as st
from frontend.pages import (
    dashboard,
    live_execution,
    new_research,
    research_history,
    research_library,
    research_report,
)

st.set_page_config(
    page_title="ScholarReview • Multi-Agent Literature Synthesis",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Injected Academic Research CSS
st.markdown("""
<style>
    /* Academic Typography: Crimson Pro (Serif for titles/abstracts) + Atkinson Hyperlegible (Clean readable body) */
    @import url('https://fonts.googleapis.com/css2?family=Atkinson+Hyperlegible:ital,wght@0,400;0,700;1,400&family=Crimson+Pro:ital,wght@0,400;0,500;0,600;0,700;1,400;1,600&family=JetBrains+Mono:wght@400;500&display=swap');

    html, body, [class*="css"] {
        font-family: 'Atkinson Hyperlegible', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
        color: #0F172A;
        background-color: #F8FAFC;
    }

    h1, h2, h3, .academic-title {
        font-family: 'Crimson Pro', Georgia, serif !important;
        font-weight: 700 !important;
        letter-spacing: -0.01em;
        color: #0F172A;
    }

    h1 {
        font-size: 2.35rem !important;
        line-height: 1.2 !important;
    }

    h2 {
        font-size: 1.65rem !important;
        border-bottom: 1px solid #E2E8F0;
        padding-bottom: 0.35rem;
        margin-top: 1.5rem !important;
    }

    h3 {
        font-size: 1.25rem !important;
    }

    /* Academic Container Padding */
    .main .block-container {
        padding-top: 1.5rem !important;
        padding-bottom: 4rem !important;
        max-width: 1240px;
    }

    /* Journal Style Header Ribbon */
    .journal-header {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-top: 4px solid #1E3A5F;
        border-radius: 6px;
        padding: 1.5rem 2rem;
        margin-bottom: 1.75rem;
        box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03);
    }
    
    .journal-meta-tag {
        display: inline-block;
        font-family: 'Atkinson Hyperlegible', sans-serif;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #1E3A5F;
        background: #E9EEF5;
        padding: 0.2rem 0.6rem;
        border-radius: 4px;
        margin-bottom: 0.5rem;
    }

    .journal-sub {
        font-size: 1.02rem;
        color: #475569;
        margin: 0;
        line-height: 1.5;
    }

    /* Telemetry Ribbon */
    .telemetry-ribbon {
        display: flex;
        gap: 1.5rem;
        flex-wrap: wrap;
        background: #F1F5F9;
        border: 1px solid #E2E8F0;
        border-radius: 6px;
        padding: 0.55rem 1rem;
        margin-bottom: 1.5rem;
        font-size: 0.8rem;
        color: #334155;
    }
    .telemetry-item {
        display: flex;
        align-items: center;
        gap: 0.35rem;
    }
    .telemetry-item strong {
        color: #0F172A;
    }

    /* Scholarly Paper & Content Cards */
    div[data-testid="stVerticalBlock"] > div[data-testid="stVerticalBlockBorderWrapper"] {
        background: #FFFFFF !important;
        border: 1px solid #E2E8F0 !important;
        border-radius: 8px !important;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04) !important;
        padding: 1.35rem !important;
        margin-bottom: 1rem !important;
    }

    /* Abstract Blockquote Style */
    .abstract-box {
        background: #F8FAFC;
        border-left: 3px solid #1E3A5F;
        padding: 1.1rem 1.4rem;
        margin: 1.25rem 0;
        border-radius: 0 6px 6px 0;
        font-size: 0.98rem;
        line-height: 1.65;
        color: #1E293B;
    }

    /* Academic Citations */
    .citation-badge {
        display: inline-block;
        background: #EFF6FF;
        color: #1E40AF;
        border: 1px solid #BFDBFE;
        font-size: 0.75rem;
        font-weight: 600;
        font-family: 'JetBrains Mono', monospace;
        padding: 0.1rem 0.45rem;
        border-radius: 4px;
        margin: 0 0.2rem;
        cursor: pointer;
    }

    /* Status Badges */
    .status-badge {
        display: inline-block;
        padding: 0.25rem 0.65rem;
        border-radius: 4px;
        font-size: 0.74rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
    }
    .status-completed { background: #ECFDF5; color: #065F46; border: 1px solid #A7F3D0; }
    .status-running { background: #EFF6FF; color: #1E40AF; border: 1px solid #BFDBFE; }
    .status-failed { background: #FEF2F2; color: #991B1B; border: 1px solid #FECACA; }
    .status-queued { background: #FFFBEB; color: #92400E; border: 1px solid #FDE68A; }

    /* Primary Academic Button (Oxford Navy) */
    button[kind="primary"] {
        background: #1E3A5F !important;
        color: #FFFFFF !important;
        border: 1px solid #1E3A5F !important;
        border-radius: 6px !important;
        font-family: 'Atkinson Hyperlegible', sans-serif !important;
        font-weight: 700 !important;
        font-size: 0.9rem !important;
        letter-spacing: 0.02em !important;
        padding: 0.55rem 1.4rem !important;
        box-shadow: 0 1px 2px rgba(30, 58, 95, 0.15) !important;
        transition: all 0.15s ease-in-out !important;
    }
    button[kind="primary"]:hover {
        background: #152A45 !important;
        border-color: #152A45 !important;
        box-shadow: 0 2px 4px rgba(30, 58, 95, 0.25) !important;
    }

    /* Secondary Buttons */
    button[kind="secondary"] {
        background: #FFFFFF !important;
        border: 1px solid #CBD5E1 !important;
        border-radius: 6px !important;
        color: #334155 !important;
        font-family: 'Atkinson Hyperlegible', sans-serif !important;
        font-weight: 600 !important;
        font-size: 0.85rem !important;
        transition: all 0.15s ease !important;
    }
    button[kind="secondary"]:hover {
        background: #F8FAFC !important;
        border-color: #94A3B8 !important;
        color: #0F172A !important;
    }

    /* Sidebar Academic Brand */
    section[data-testid="stSidebar"] {
        background-color: #0F172A !important;
        border-right: 1px solid #1E293B;
    }
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p,
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] span {
        color: #CBD5E1;
    }

    /* Metric Card Polish */
    div[data-testid="stMetric"] {
        background: #FFFFFF;
        border: 1px solid #E2E8F0;
        border-radius: 8px;
        padding: 0.9rem 1.2rem;
        box-shadow: 0 1px 2px rgba(0,0,0,0.02);
    }
    div[data-testid="stMetricLabel"] {
        font-size: 0.78rem !important;
        font-weight: 700 !important;
        text-transform: uppercase !important;
        letter-spacing: 0.06em !important;
        color: #64748B !important;
    }
    div[data-testid="stMetricValue"] {
        font-family: 'Crimson Pro', Georgia, serif !important;
        font-size: 1.85rem !important;
        font-weight: 700 !important;
        color: #0F172A !important;
    }

    /* Tabs Styling */
    div[data-testid="stTabs"] button[role="tab"] {
        font-family: 'Atkinson Hyperlegible', sans-serif !important;
        font-size: 0.9rem !important;
        font-weight: 600 !important;
        color: #64748B !important;
        padding: 0.5rem 1rem !important;
    }
    div[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {
        color: #1E3A5F !important;
        border-bottom: 2px solid #1E3A5F !important;
    }
</style>
""", unsafe_allow_html=True)

from frontend.navigation import PAGES

navigation = st.navigation({
    "Academic Synthesis": list(PAGES.values())
})

with st.sidebar:
    st.markdown("""
        <div style="padding: 1rem 0 1.25rem 0; border-bottom: 1px solid #334155; margin-bottom: 1rem;">
            <div style="display: flex; align-items: center; gap: 0.6rem; margin-bottom: 0.35rem;">
                <span style="font-size: 1.4rem;">🎓</span>
                <span style="font-family: 'Crimson Pro', serif; font-size: 1.25rem; font-weight: 700; color: #FFFFFF; letter-spacing: -0.01em;">
                    ScholarReview Lab
                </span>
            </div>
            <p style="font-size: 0.75rem; color: #94A3B8; margin: 0; line-height: 1.4;">
                Evidence-Grounded Literature Review System • Page Provenance Protected
            </p>
        </div>
    """, unsafe_allow_html=True)

navigation.run()
