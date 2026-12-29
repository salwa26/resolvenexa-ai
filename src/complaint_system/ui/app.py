"""Streamlit web interface for the ResolveNexa AI workspace.

This module provides the interactive demonstration page: transcript input
(upload, demo conversations, or the synthetic sample library), agent
evaluation panels, human approval gate, and agent actions replay.

Run modes (RESOLVENEXA_MODE environment variable):
    live — local Strands agents backed by a local Ollama model (default).
    demo — clearly-labelled demonstration mode with scripted, rule-based
           outputs and zero model calls (used for Streamlit Community Cloud).
"""

import os
import time

import streamlit as st
from streamlit.runtime.scriptrunner import add_script_run_ctx, get_script_run_ctx

from complaint_system.config.loader import ConfigurationLoader, ConfigurationError
from complaint_system import guards
from complaint_system.secrets_bridge import apply_secrets
from complaint_system.agents.demo_agent import DemoSupervisorAgent
from complaint_system.sample_data import SAMPLE_CASES
from complaint_system import store
from .layout import PanelLayout
from .conversation import ConversationRenderer
from .evaluation import EvaluationRenderer
from .actions import ActionsRenderer
from .approval import render_approval_gate, render_approval_dismissed
from .session import (
    initialize_session_state,
    get_messages,
    add_message,
    clear_chat_history,
    is_valid_transcript,
)
from .streaming import StreamingSupervisorAgent, SplitPanelStreamingHandler
from .mock_conversation import SAMPLE_CONVERSATIONS, ConversationSimulator

MODE_ENV = "RESOLVENEXA_MODE"
REMOTE_ENABLED_ENV = "RESOLVENEXA_ENABLE_REMOTE"
COMPLAINTS_AGENT_ENDPOINT_ENV = "COMPLAINTS_AGENT_ENDPOINT"


def get_run_mode() -> str:
    """Return the application run mode: "live" (LLM agents) or "demo"."""
    mode = os.environ.get(MODE_ENV, "live").strip().lower()
    return mode if mode in ("live", "demo") else "live"


def _effective_mode() -> str:
    """Resolve the mode after any explicit user fallback to demonstration mode."""
    if st.session_state.get("demo_override") or st.session_state.get("hosted_exhausted"):
        return "demo"
    return get_run_mode()


def _render_exhausted_notice(container, reason: str) -> None:
    """Explain a hosted-limit situation and offer labelled Demonstration Mode."""
    with container:
        st.warning(reason)
        col1, col2 = st.columns([1, 1])
        with col1:
            if st.button("🎬 Continue in Demonstration Mode", key="fallback_demo_button"):
                st.session_state["demo_override"] = True
                st.rerun()
        with col2:
            if st.button("↻ Retry live analysis", key="fallback_retry_button"):
                st.session_state.pop("hosted_exhausted", None)
                st.session_state.pop("demo_override", None)
                st.rerun()


def _remote_endpoint_enabled() -> bool:
    enabled = os.environ.get(REMOTE_ENABLED_ENV, "").strip().lower() in ("1", "true", "yes")
    return enabled or bool(os.environ.get(COMPLAINTS_AGENT_ENDPOINT_ENV, "").strip())


def render_live_conversation(
    conversation_idx: int,
    conversation_container,
    evaluation_container,
    actions_container,
    complaints_agent_endpoint: str | None = None,
) -> None:
    """Play a mock conversation and then analyze it."""
    sample = SAMPLE_CONVERSATIONS[conversation_idx]

    turn_placeholder = conversation_container.empty()
    accumulated_turns = []

    def on_turn(turn, index):
        accumulated_turns.append(turn)
        lines = []
        for t in accumulated_turns:
            if t.speaker == "Agent":
                lines.append(
                    f'<div style="padding: 0.3rem 0;">'
                    f'<span style="color: #1976d2; font-weight: 600;">🎧 Agent:</span> {t.message}</div>'
                )
            else:
                lines.append(
                    f'<div style="padding: 0.3rem 0;">'
                    f'<span style="color: #28a745; font-weight: 600;">👤 Customer:</span> {t.message}</div>'
                )

        turn_placeholder.markdown(
            f'<div style="background-color: var(--secondary-background-color); '
            f'border-left: 4px solid #1976d2; padding: 1rem; margin: 0.5rem 0; '
            f'border-radius: 0 8px 8px 0;">{"".join(lines)}</div>',
            unsafe_allow_html=True,
        )

    simulator = ConversationSimulator(sample, on_turn, min_delay=1.0, max_delay=3.0)
    transcript = simulator.play_all()

    turn_placeholder.empty()
    handle_transcript(transcript, conversation_container, evaluation_container, actions_container, complaints_agent_endpoint=complaints_agent_endpoint)


def display_history(conversation_container, evaluation_container, actions_container) -> None:
    """Render all messages from session state to separate panels."""
    messages = get_messages()
    ConversationRenderer().render_history(conversation_container, messages)
    EvaluationRenderer().render_history(evaluation_container, messages)
    ActionsRenderer().render_history(actions_container, messages)


def _record_interaction(response, transcript: str, mode: str) -> None:
    """Persist the processed interaction for the Dashboard page."""
    try:
        record_id = store.record_interaction(response, transcript, mode=mode)
        messages = get_messages()
        if messages and messages[-1].role == "assistant":
            messages[-1].record_id = record_id
    except Exception:
        # Persistence is a nice-to-have for the dashboard; never break the demo.
        pass


def _stream_demo_outputs(handler: SplitPanelStreamingHandler, response) -> None:
    """Replay demonstration-mode outputs through the streaming placeholders."""
    supervisor_text = DemoSupervisorAgent.supervisor_text(response)
    complaints_text = DemoSupervisorAgent.complaints_text(response)

    for chunk in supervisor_text.split(" "):
        handler.handle_token(chunk + " ")
        time.sleep(0.01)

    if response.is_complaint:
        handler.handle_agent_change("complaints")
        for line in complaints_text.split("\n"):
            handler.handle_token(line + "\n")
            time.sleep(0.02)

    handler.finalize()


def _clean_complaints_text(text: str, response) -> str:
    """Drop the supervisor classification JSON that can bleed into the
    Complaints Agent panel when the model emits final text after its tool
    call. Keeps the readable assessment; falls back to the agent summary."""
    if not text:
        return DemoSupervisorAgent.complaints_text(response)
    if '"classification"' in text:
        head = text.split("{", 1)[0].strip()
        if head:
            return head
        return DemoSupervisorAgent.complaints_text(response)
    return text


def handle_transcript(
    transcript: str,
    conversation_container,
    evaluation_container,
    actions_container,
    complaints_agent_endpoint: str | None = None,
) -> None:
    """Process a transcript through the agent path and queue approval if needed."""
    mode = _effective_mode()
    store_mode = "demo" if mode == "demo" else f"live-{guards.hosted_provider() or 'ollama'}"

    user_message = add_message(role="user", content=transcript)
    ConversationRenderer().render_transcript(conversation_container, user_message)

    spinner_placeholder = conversation_container.empty()
    spinner_placeholder.status(
        "Analyzing transcript (Demonstration Mode)…" if mode == "demo" else "Analyzing transcript…",
        expanded=False,
        state="running",
    )

    try:
        criteria = ConfigurationLoader.load_from_default()

        provider = guards.hosted_provider()
        if mode == "live" and provider:
            api_key_env = "GROQ_API_KEY" if provider == "groq" else "GEMINI_API_KEY"
            if not os.environ.get(api_key_env, "").strip():
                spinner_placeholder.empty()
                _render_exhausted_notice(
                    evaluation_container,
                    reason=(
                        f"Live hosted analysis is configured for {provider.capitalize()}, but the free "
                        f"API key ({api_key_env}) is not set. Add it to Streamlit Secrets when hosted, "
                        "or to your environment when testing locally."
                    ),
                )
                return
            allowed, reason = guards.try_begin_run(st.session_state.get("run_count", 0))
            if not allowed:
                spinner_placeholder.empty()
                _render_exhausted_notice(evaluation_container, reason=reason)
                return
            st.session_state["run_count"] = st.session_state.get("run_count", 0) + 1

        streaming_handler = SplitPanelStreamingHandler(evaluation_container=evaluation_container)

        if mode == "demo":
            agent = DemoSupervisorAgent(criteria)
            streaming_handler.initialize_placeholders()
            response = agent.process_transcript(transcript)
            _stream_demo_outputs(streaming_handler, response)
        else:
            agent = StreamingSupervisorAgent(criteria, complaints_agent_endpoint=complaints_agent_endpoint)
            ctx = get_script_run_ctx()

            def on_token(token: str) -> None:
                add_script_run_ctx(ctx=ctx)

            def on_agent_change(agent_name: str) -> None:
                add_script_run_ctx(ctx=ctx)

            streaming_handler = SplitPanelStreamingHandler(
                evaluation_container=evaluation_container,
                on_token=on_token,
                on_agent_change=on_agent_change,
            )
            streaming_handler.initialize_placeholders()

            response = agent.process_transcript_streaming(
                transcript,
                streaming_handler.handle_token,
                streaming_handler.handle_agent_change,
            )

        cleaned_complaints = _clean_complaints_text(
            streaming_handler.complaints_content, response
        )
        streaming_handler.complaints_content = cleaned_complaints
        final_content = streaming_handler.finalize() or response.summary
        spinner_placeholder.empty()
        complaints_raw = cleaned_complaints

        complaints_column = streaming_handler.get_complaints_column()
        if complaints_column:
            EvaluationRenderer().render_classification_result(complaints_column, response)

        if response.is_complaint:
            add_message(
                role="assistant",
                content=final_content,
                agent_response=response,
                actions_approved=False,
                complaints_content=complaints_raw,
            )
            st.session_state["pending_approval"] = "waiting"
            st.session_state["pending_approval_response"] = response
            try:
                st.session_state["pending_approval_record_id"] = (
                    store.record_interaction(response, transcript, mode=store_mode)
                )
            except Exception:
                st.session_state["pending_approval_record_id"] = None
            st.rerun()
        else:
            ActionsRenderer().render_actions_streaming(actions_container, response)
            add_message(
                role="assistant",
                content=final_content,
                agent_response=response,
                complaints_content=complaints_raw,
            )
            _record_interaction(response, transcript, store_mode)

    except ConfigurationError as e:
        spinner_placeholder.empty()
        with evaluation_container:
            st.error(f"Configuration error: {e}")
    except Exception as e:
        message = str(e)
        if mode == "live" and ("429" in message or "rate limit" in message.lower()):
            try:
                guards.mark_rate_limited()
            except Exception:
                pass
            spinner_placeholder.empty()
            _render_exhausted_notice(
                evaluation_container,
                reason=(
                    "The free hosted model provider is rate limiting requests right now. "
                    "You can continue with the clearly-labelled demonstration mode, or retry shortly."
                ),
            )
            return
        spinner_placeholder.empty()
        import traceback
        with evaluation_container:
            st.error(f"An error occurred while processing your request: {e}")
            with st.expander("Error Details"):
                st.code(traceback.format_exc(), language="python")


def _handle_pending_approval(actions_container) -> None:
    """Render the approval gate or process an approval decision."""
    approval_state = st.session_state.get("pending_approval")
    pending_response = st.session_state.get("pending_approval_response")

    if not pending_response:
        return

    if approval_state == "waiting":
        render_approval_gate(actions_container, pending_response)

    elif approval_state == "approved":
        messages = get_messages()
        for msg in reversed(messages):
            if msg.role == "assistant" and not msg.actions_approved and msg.agent_response is pending_response:
                msg.actions_approved = True
                break
        ActionsRenderer().render_actions_streaming(actions_container, pending_response)

        record_id = st.session_state.get("pending_approval_record_id")
        if record_id:
            try:
                store.set_approval_status(record_id, approved=True)
            except Exception:
                pass

        st.session_state.pop("pending_approval", None)
        st.session_state.pop("pending_approval_response", None)
        st.session_state.pop("pending_approval_record_id", None)

    elif approval_state == "dismissed":
        record_id = st.session_state.get("pending_approval_record_id")
        if record_id:
            try:
                store.set_approval_status(record_id, approved=False)
            except Exception:
                pass
        render_approval_dismissed(actions_container)
        st.session_state.pop("pending_approval", None)
        st.session_state.pop("pending_approval_response", None)
        st.session_state.pop("pending_approval_record_id", None)


def _render_sidebar(agentcore_endpoint_provider) -> str | None:
    """Render the workspace sidebar and return the effective remote endpoint."""
    endpoint = None
    with st.sidebar:
        mode = _effective_mode()
        if mode == "demo":
            st.success("🎬 Demonstration Mode — scripted outputs, no model calls")
            st.caption(
                "Live Mode runs the real agents: locally with Ollama on your machine, or with a "
                "free hosted model when deployed. Demonstration Mode is the labelled fallback."
            )
            if st.session_state.get("demo_override") or st.session_state.get("hosted_exhausted"):
                if st.button("↻ Return to Live Mode", use_container_width=True):
                    st.session_state.pop("demo_override", None)
                    st.session_state.pop("hosted_exhausted", None)
                    st.rerun()
        else:
            provider = guards.hosted_provider()
            if provider:
                st.success(f"🖥️ Live Mode — real agent inference via {provider.capitalize()} free tier")
                api_key_env_value = os.environ.get(
                    "GROQ_API_KEY" if provider == "groq" else "GEMINI_API_KEY", ""
                )
                st.caption(
                    f"Provider API key length: {len(api_key_env_value.strip())} characters "
                    "(diagnostic only; the key itself is never displayed)"
                )
                try:
                    usage = guards.usage_today()
                    st.caption(
                        f"Free-tier guard: {usage['requests_remaining']} of "
                        f"{usage['request_budget']} daily requests remaining."
                    )
                except Exception:
                    pass
                api_key_env = "GROQ_API_KEY" if provider == "groq" else "GEMINI_API_KEY"
                if not os.environ.get(api_key_env, "").strip():
                    st.warning(
                        f"{api_key_env} is not set. Add it to Streamlit Secrets (hosted) or your "
                        "environment (local testing) to enable live hosted analysis."
                    )
            else:
                st.success("🖥️ Live Mode — local Strands agents with Ollama")
                st.caption("Runs entirely on your machine. No cloud calls, no AWS credentials.")

        st.divider()

        if agentcore_endpoint_provider:
            st.header("⚙️ Advanced")
            use_remote = st.toggle(
                "Use remote complaints agent endpoint",
                value=False,
                key="use_agentcore",
            )
            if use_remote:
                endpoint = st.text_input(
                    "Remote agent endpoint URL",
                    value=os.environ.get(COMPLAINTS_AGENT_ENDPOINT_ENV, ""),
                    placeholder="https://your-agent-endpoint",
                    key="agentcore_endpoint",
                )
                if endpoint:
                    st.info("🌐 Remote complaints agent configured")
                else:
                    st.error("Enter an endpoint URL to connect")

        st.divider()

        st.header("📄 Upload Transcript")
        uploaded_file = st.file_uploader(
            "Upload a .txt file containing a call transcript",
            type=["txt"],
            key="transcript_upload",
        )
        if uploaded_file is not None:
            if "last_uploaded_file" not in st.session_state or st.session_state["last_uploaded_file"] != uploaded_file.name:
                st.session_state["last_uploaded_file"] = uploaded_file.name
                st.session_state["pending_transcript"] = uploaded_file.read().decode("utf-8")
                st.rerun()

        st.divider()

        st.header("🎭 Demo Conversations")
        st.markdown("Select a sample conversation:")

        for idx, sample in enumerate(SAMPLE_CONVERSATIONS):
            icon = "🚨" if "complaint" in sample.name.lower() or "dispute" in sample.name.lower() else "💬"
            if st.button(f"{icon} {sample.name}", key=f"demo_{idx}", use_container_width=True):
                st.session_state["pending_demo"] = idx
                st.rerun()

        st.divider()

        st.header("📚 Sample Library")
        for case in SAMPLE_CASES:
            icon = "🚨" if case.is_complaint else "💬"
            if st.button(f"{icon} {case.title}", key=f"sample_{case.sample_id}", use_container_width=True):
                st.session_state["pending_transcript"] = case.transcript
                st.rerun()

        st.divider()

        st.header("Options")
        if st.button("🗑️ Clear History"):
            clear_chat_history()
            st.rerun()

    return endpoint


def main() -> None:
    """Main entry point for the ResolveNexa AI workspace page."""
    apply_secrets()
    st.set_page_config(page_title="ResolveNexa AI — Workspace", page_icon="🛰️", layout="wide")

    st.title("🛰️ ResolveNexa AI — Complaint Intelligence Workspace")
    st.markdown(
        "Upload a customer call transcript, pick a demo conversation, or load a sample from the "
        "library. The Supervisor Agent classifies the interaction and routes complaints to the "
        "Complaints Agent for severity, routing, and recommended actions — with a human approval "
        "step before anything executes."
    )
    st.info(
        "📌 The \"Agent Actions\" calls to the case management system are mocked for this demo. "
        "In production they would connect to your real ticketing or CRM system."
    )

    initialize_session_state()

    remote_enabled = get_run_mode() == "live" and _remote_endpoint_enabled()
    effective_endpoint = _render_sidebar(agentcore_endpoint_provider=remote_enabled)

    layout = PanelLayout()
    conversation_container, evaluation_container, actions_container = layout.create_layout()

    display_history(conversation_container, evaluation_container, actions_container)

    if "pending_approval" in st.session_state:
        _handle_pending_approval(actions_container)

    if "pending_transcript" in st.session_state:
        transcript = st.session_state.pop("pending_transcript")
        if is_valid_transcript(transcript):
            handle_transcript(transcript, conversation_container, evaluation_container, actions_container, complaints_agent_endpoint=effective_endpoint)
        else:
            st.warning("Uploaded file was empty or contained only whitespace.")

    if "pending_demo" in st.session_state:
        demo_idx = st.session_state.pop("pending_demo")
        render_live_conversation(demo_idx, conversation_container, evaluation_container, actions_container, complaints_agent_endpoint=effective_endpoint)


if __name__ == "__main__":
    main()
