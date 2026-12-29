"""ResolveNexa AI — Privacy policy page."""

import os
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

import streamlit as st


def main() -> None:
    st.set_page_config(page_title="ResolveNexa AI — Privacy", page_icon="🔒", layout="wide")
    st.title("🔒 Privacy Policy")

    st.markdown(
        "**ResolveNexa AI demonstration build.** This policy describes how the public "
        "demonstration of ResolveNexa AI handles information."
    )

    st.header("Data we process")
    st.markdown(
        "- Transcripts you paste or upload in the workspace are processed to produce the "
        "classification, severity, routing, and action results you see.\n"
        "- In Live Mode on a local machine, processing happens entirely on that machine "
        "using a local model. Nothing is sent to an external AI provider.\n"
        "- In hosted Demonstration Mode, classification and routing are produced by "
        "scripted, rule-based logic — no language model is invoked at all."
    )

    st.header("What we store")
    st.markdown(
        "- Interaction results (classification, severity, category, routing, approval status) "
        "are stored to build the dashboard.\n"
        "- The hosted demonstration stores session-scoped data only; the local build writes "
        "to a SQLite file on your own machine (resolvenexa.db), which you can delete at any time."
    )

    st.header("What we never do")
    st.markdown(
        "- We do not sell or share demonstration data.\n"
        "- We do not use demonstration transcripts for training.\n"
        "- We do not ask for or store credentials, payment details, or personal identifiers."
    )

    st.header("Synthetic data notice")
    st.markdown(
        "All sample transcripts shipped with ResolveNexa AI are fictional and created for "
        "demonstration purposes. Any resemblance to real persons or accounts is coincidental."
    )

    st.header("Enterprise deployments")
    st.markdown(
        "For production use inside a bank, insurer, or IT enterprise, ResolveNexa AI is "
        "designed to run inside your own environment so transcripts never leave your "
        "infrastructure. Data retention, deletion, and audit requirements are then governed "
        "by your internal policies."
    )

    st.caption("Questions? Contact privacy@resolvenexa.com (placeholder address for the MVP).")


if __name__ == "__main__":
    main()
