"""ResolveNexa AI — Contact page."""

import os
os.environ.setdefault("OTEL_SDK_DISABLED", "true")

import streamlit as st


def main() -> None:
    st.set_page_config(page_title="ResolveNexa AI — Contact", page_icon="✉️", layout="wide")
    st.title("✉️ Contact")

    st.markdown(
        "Interested in running ResolveNexa AI for your complaint handling team? "
        "We are happy to walk you through a live demonstration with your own anonymized "
        "transcript samples."
    )

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Reach us")
        st.markdown(
            "- Website: [resolvenexa.com](https://resolvenexa.com)\n"
            "- Email: hello@resolvenexa.com\n"
            "- Demo requests: demos@resolvenexa.com"
        )
    with col2:
        st.subheader("What to include")
        st.markdown(
            "- Your industry (banking, insurance, IT enterprise).\n"
            "- Approximate monthly complaint volume.\n"
            "- Whether you need on-premise or hosted evaluation."
        )

    st.divider()
    st.caption("Placeholder contact details for the MVP. Replace them before publishing the public site.")


if __name__ == "__main__":
    main()
