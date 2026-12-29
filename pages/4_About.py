"""ResolveNexa AI — About page."""

import os
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

import streamlit as st


def main() -> None:
    st.set_page_config(page_title="ResolveNexa AI — About", page_icon="ℹ️", layout="wide")
    st.title("ℹ️ About ResolveNexa AI")

    st.markdown(
        "ResolveNexa AI is an agentic complaint and grievance management product for banks, "
        "insurance companies, and IT enterprises. It reads customer interaction transcripts, "
        "classifies them, and turns genuine complaints into routed, severity-assessed cases "
        "with recommended actions — while keeping a human in charge of every execution step."
    )

    st.header("What makes it agentic")
    st.markdown(
        "- A **Supervisor Agent** reads each transcript and decides whether it is a complaint, "
        "citing matched criteria and written reasoning.\n"
        "- Genuine complaints are handed to a **Complaints Agent** through real tool calling.\n"
        "- The Complaints Agent decides severity, category, routing team, actions, and next steps.\n"
        "- A **human approval gate** stands between recommendations and execution."
    )

    st.header("Technology")
    st.markdown(
        "- Python backend with the open-source Strands Agents SDK.\n"
        "- Streamlit frontend.\n"
        "- Local LLM inference through Ollama in Live Mode.\n"
        "- SQLite for the results dashboard.\n"
        "- A clearly-labelled Demonstration Mode for hosted environments."
    )

    st.header("Attribution and licenses")
    st.markdown(
        "ResolveNexa AI is derived from Amazon's sample customer complaint classification agent "
        "(MIT-0 license, see LICENSE and NOTICE in this repository) and builds on the open-source "
        "Strands Agents SDK and Streamlit. We gratefully acknowledge those projects. All customer "
        "data shown in this product is synthetic."
    )


if __name__ == "__main__":
    main()
