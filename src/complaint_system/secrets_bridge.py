"""Bridge Streamlit Secrets into environment variables.

Hosted deployments (Streamlit Community Cloud) store configuration only in
Streamlit Secrets — never in Git. The agent factory reads environment
variables, so this module copies selected secret values into os.environ at
startup. Local runs without a secrets file are unaffected: every failure
path is swallowed on purpose.
"""

import os

BRIDGED_KEYS = (
    # Hosted provider selection and run mode
    "RESOLVENEXA_MODEL_PROVIDER",
    "RESOLVENEXA_MODE",
    # Hosted provider credentials (free-tier API keys)
    "GROQ_API_KEY",
    "GEMINI_API_KEY",
    # Model selection
    "GROQ_MODEL",
    "GEMINI_MODEL",
    "OLLAMA_MODEL",
    # Guard / token-limit settings
    "RESOLVENEXA_MAX_TOKENS",
    "RESOLVENEXA_DAILY_REQUEST_BUDGET",
    "RESOLVENEXA_DAILY_TOKEN_BUDGET",
    "RESOLVENEXA_SESSION_RUN_BUDGET",
    "RESOLVENEXA_GPT_OSS_STOP_TOKENS",
)


def apply_secrets() -> None:
    """Copy Streamlit Secrets (if present) into process environment variables.

    Existing environment variables always win, so local .env-style workflows
    keep working. Safe to call in any environment, including plain scripts
    without Streamlit.
    """
    try:
        import streamlit as st
        secrets = st.secrets  # noqa: F841 - accessed lazily per key below
    except Exception:
        return

    for key in BRIDGED_KEYS:
        try:
            value = st.secrets.get(key, None)
        except Exception:
            value = None
        if value is None:
            continue
        if not os.environ.get(key):
            os.environ[key] = str(value)
