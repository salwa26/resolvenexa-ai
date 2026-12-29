"""ResolveNexa AI — synthetic sample library page."""

import os
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

import streamlit as st

from complaint_system.sample_data import SAMPLE_CASES


def main() -> None:
    st.set_page_config(page_title="ResolveNexa AI — Samples", page_icon="📚", layout="wide")
    st.title("📚 Sample Complaint Library")
    st.caption("All transcripts are synthetic demonstration data. No real customer information is used.")

    st.page_link("pages/1_Live_Demo.py", label="⚡ Jump to the workspace", icon="🚀")

    industries = {}
    for case in SAMPLE_CASES:
        industries.setdefault(case.industry, []).append(case)

    for industry, cases in industries.items():
        st.header(industry)
        for case in cases:
            label = "🚨 Complaint" if case.is_complaint else "💬 Non-complaint"
            with st.expander(f"{label} — {case.title}"):
                st.markdown("**Expected highlights:** " + " · ".join(case.expected_highlights))
                st.text(case.transcript)
                if st.button("Run this sample in the workspace", key=f"run_{case.sample_id}"):
                    st.session_state["pending_transcript"] = case.transcript
                    st.switch_page("pages/1_Live_Demo.py")
        st.divider()


if __name__ == "__main__":
    main()
