import streamlit as st
from frontend.pages import (
    dashboard,
    live_execution,
    new_research,
    research_history,
    research_library,
    research_report,
)

PAGES = {
    "dashboard": st.Page(dashboard.render, title="Scholar Overview", icon="🏛️", url_path="dashboard", default=True),
    "new_research": st.Page(new_research.render, title="Conduct Literature Review", icon="🔍", url_path="new-research"),
    "live_execution": st.Page(live_execution.render, title="Agent Execution Telemetry", icon="⚡", url_path="live-execution"),
    "report": st.Page(research_report.render, title="Peer-Reviewed Synthesis Report", icon="📑", url_path="report"),
    "library": st.Page(research_library.render, title="Corpus Document Repository", icon="📚", url_path="library"),
    "history": st.Page(research_history.render, title="Systematic Review Archives", icon="🕒", url_path="history"),
}
