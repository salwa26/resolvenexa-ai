"""ResolveNexa AI — Streamlit entry point (Home / landing page).

Run with:
    streamlit run streamlit_app.py

The landing page presents the product; the interactive workspace, dashboard,
sample library, about, contact, and privacy pages live under pages/.
"""

import os
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

from complaint_system.secrets_bridge import apply_secrets

apply_secrets()

import streamlit as st


def main() -> None:
    st.set_page_config(page_title="ResolveNexa AI", page_icon="🛰️", layout="wide")

    st.markdown(
        "<div style='text-align:center; padding:1.2rem 0 0.4rem 0;'>"
        "<div style='font-size:0.85rem; letter-spacing:0.25em; opacity:0.65;'>"
        "AGENTIC COMPLAINT INTELLIGENCE</div></div>",
        unsafe_allow_html=True,
    )
    st.title("🛰️ ResolveNexa AI")
    st.markdown(
        "<h4 style='text-align:center; opacity:0.85; margin-top:-0.4rem;'>"
        "Intelligent complaint and grievance management for banks, insurers, and IT enterprises."
        "</h4>",
        unsafe_allow_html=True,
    )

    st.divider()

    left, right = st.columns([3, 2])

    with left:
        st.header("The problem")
        st.markdown(
            "Customer service teams drown in transcripts. Every call, email, and chat must be "
            "read by a human to answer four questions: is this a complaint, how severe is it, "
            "which team owns it, and what should happen next? Manual triage is slow, "
            "inconsistent, and lets high-risk complaints sit in the wrong queue for days."
        )
        st.header("The solution")
        st.markdown(
            "ResolveNexa AI runs a supervisor agent and a specialist complaints agent "
            "side by side. The supervisor reads the interaction, classifies it with reasons, "
            "and routes genuine complaints to the specialist agent, which returns severity, "
            "category, the correct routing team, recommended actions, and next steps. "
            "A human approves every recommendation before any action executes."
        )
        st.header("Why teams choose it")
        st.markdown(
            "- **Agentic, not a chatbot** — real tool-calling agents with an approval gate.\n"
            "- **Runs locally** — Python, Streamlit, and a local LLM. No cloud bill.\n"
            "- **Audit-friendly** — every decision comes with reasoning and matched criteria.\n"
            "- **Human-in-the-loop** — nothing executes without explicit approval."
        )

    with right:
        st.subheader("Try it now")
        st.page_link("pages/1_Live_Demo.py", label="⚡ Open the interactive workspace", icon="🚀")
        st.page_link("pages/2_Dashboard.py", label="📊 View the results dashboard", icon="📈")
        st.page_link("pages/3_Sample_Complaints.py", label="📚 Browse synthetic sample complaints", icon="🗂️")
        st.page_link("pages/4_About.py", label="ℹ️ About ResolveNexa AI", icon="🧭")
        st.page_link("pages/5_Contact.py", label="✉️ Contact", icon="📮")
        st.page_link("pages/6_Privacy.py", label="🔒 Privacy policy", icon="🛡️")

        st.divider()
        st.markdown(
            "**Landing page:** [resolvenexa.com](https://resolvenexa.com)  \n"
            "**Demo data:** 100% synthetic. No real customer information is used."
        )

    st.divider()

    st.header("How it works")
    st.markdown(
        "1. Paste, upload, or pick a synthetic transcript.\n"
        "2. The Supervisor Agent classifies it with matched criteria and reasoning.\n"
        "3. Complaints are routed to the Complaints Agent for severity, category, and team routing.\n"
        "4. You review and approve the recommendation.\n"
        "5. The results land in the dashboard with a full audit trail."
    )


if __name__ == "__main__":
    main()
