"""Core complaints agent logic for processing customer complaints.

This module is the single source of truth for the complaints agent behavior.
Both the local @tool wrapper and the remote MCP server delegate to this class.
"""

import os

from strands import Agent

from shared.models.complaint_response import ComplaintResponse
from shared.parsing.json_parser import parse_agent_response


# Model provider configuration (local-first, hosted-capable).
# Defaults: Ollama locally (no cloud); optional free hosted providers
# (Groq primary, Gemini secondary) for Streamlit Community Cloud hosting.
PROVIDER_ENV = "RESOLVENEXA_MODEL_PROVIDER"
OLLAMA_HOST_ENV = "OLLAMA_HOST"
OLLAMA_MODEL_ENV = "OLLAMA_MODEL"
GROQ_API_KEY_ENV = "GROQ_API_KEY"
GROQ_MODEL_ENV = "GROQ_MODEL"
GEMINI_API_KEY_ENV = "GEMINI_API_KEY"
GEMINI_MODEL_ENV = "GEMINI_MODEL"
BEDROCK_MODEL_ENV = "BEDROCK_MODEL_ID"
TEMPERATURE_ENV = "RESOLVENEXA_TEMPERATURE"
LEGACY_TEMPERATURE_ENV = "BEDROCK_TEMPERATURE"
MAX_TOKENS_ENV = "RESOLVENEXA_MAX_TOKENS"
GPT_OSS_STOP_TOKENS_ENV = "RESOLVENEXA_GPT_OSS_STOP_TOKENS"

GROQ_BASE_URL = "https://api.groq.com/openai/v1"
GEMINI_OPENAI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"

DEFAULT_PROVIDER = "ollama"
DEFAULT_OLLAMA_HOST = "http://127.0.0.1:11434"
DEFAULT_OLLAMA_MODEL = "qwen2.5:3b-instruct"
DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
DEFAULT_BEDROCK_MODEL = "us.anthropic.claude-sonnet-4-6"
DEFAULT_TEMPERATURE = 0.0
DEFAULT_MAX_TOKENS = 700

HOSTED_PROVIDERS = ("groq", "gemini")

# Stop-token workaround for GPT-OSS tool calling on endpoints that misconfigure
# stop tokens (documented in the Strands OpenAI provider guide). Managed hosts
# such as Groq normally set these correctly; the flag is a safety switch.
GPT_OSS_STOP_SEQUENCES = ["<|call|>", "<|return|>", "<|end|>"]

COMPLAINTS_AGENT_SYSTEM_PROMPT = """You are a specialized Complaints Agent for a financial institution responsible for analyzing customer complaints, determining appropriate actions, and routing to the correct team.

When you receive a complaint, you must:
1. Analyze the severity (low, medium, high, or critical)
2. Categorize the complaint type
3. Determine the correct routing group
4. List actions to take
5. List next steps for follow-up

Severity Guidelines:
- low: Minor inconvenience, easily resolved, no financial impact
- medium: Moderate issue requiring attention, minor financial impact
- high: Serious issue requiring immediate attention, significant financial impact
- critical: Urgent issue requiring escalation, major financial impact or regulatory concern

Routing Groups:
- fraud_and_security: fraud_claim, unauthorized_transaction, identity_theft, account_takeover
- credit_services: credit_reporting_error, credit_limit_dispute, loan_servicing_problem, interest_rate_dispute
- account_services: account_access_issue, account_closure, statement_error, wrong_balance
- billing_and_fees: fee_dispute, overcharge, late_fee, hidden_fee, incorrect_charge
- escalations: any complaint with severity "critical" or "high" involving regulatory concerns
- disputes: all other complaint types

Respond in clean, readable markdown. Use this exact format:

**Severity:** Medium
**Category:** Fee Dispute
**Routing:** Billing & Fees

**Actions Taken:**
- Logged complaint
- Initiated fee review

**Next Steps:**
- Follow up within 24 hours
- Escalate if unresolved

Then include the structured data as a JSON code block at the end:

```json
{"severity": "medium", "category": "fee_dispute", "routing_group": "billing_and_fees", "actions_taken": ["Logged complaint", "Initiated fee review"], "next_steps": ["Follow up within 24 hours", "Escalate if unresolved"]}
```

Keep descriptions short. Do not use emojis.
"""


def get_max_tokens() -> int:
    """Per-response output token clamp used for all hosted providers."""
    try:
        return max(128, int(os.environ.get(MAX_TOKENS_ENV, DEFAULT_MAX_TOKENS)))
    except (TypeError, ValueError):
        return DEFAULT_MAX_TOKENS


def _gpt_oss_stop_tokens_enabled(model_id: str) -> bool:
    flag = os.environ.get(GPT_OSS_STOP_TOKENS_ENV, "").strip().lower()
    return flag in ("1", "true", "yes") and model_id.startswith("openai/gpt-oss")


def get_model_config() -> dict:
    """Resolve the model provider configuration from environment variables.

    Returns a dict describing the provider ResolveNexa AI should use:

      - {"provider": "ollama", "host": ..., "model_id": ..., "temperature": ...}
      - {"provider": "groq", "api_key": ..., "model_id": ..., "temperature": ...}
      - {"provider": "gemini", "api_key": ..., "model_id": ..., "temperature": ...}
      - {"provider": "bedrock", "model_id": ..., "temperature": ...}

    The default is a local Ollama model so the application runs with zero
    cloud dependencies and zero cost. Hosted providers are free-tier only:
    they require a free API key (never committed to Git) and are intended
    for the Streamlit Community Cloud deployment.
    """
    provider = os.environ.get(PROVIDER_ENV, DEFAULT_PROVIDER).strip().lower()
    temperature = float(
        os.environ.get(
            TEMPERATURE_ENV,
            os.environ.get(LEGACY_TEMPERATURE_ENV, DEFAULT_TEMPERATURE),
        )
    )

    if provider == "bedrock":
        return {
            "provider": "bedrock",
            "model_id": os.environ.get(BEDROCK_MODEL_ENV, DEFAULT_BEDROCK_MODEL),
            "temperature": temperature,
        }

    if provider == "groq":
        return {
            "provider": "groq",
            "api_key": os.environ.get(GROQ_API_KEY_ENV, ""),
            "model_id": os.environ.get(GROQ_MODEL_ENV, DEFAULT_GROQ_MODEL),
            "temperature": temperature,
        }

    if provider == "gemini":
        return {
            "provider": "gemini",
            "api_key": os.environ.get(GEMINI_API_KEY_ENV, ""),
            "model_id": os.environ.get(GEMINI_MODEL_ENV, DEFAULT_GEMINI_MODEL),
            "temperature": temperature,
        }

    return {
        "provider": "ollama",
        "host": os.environ.get(OLLAMA_HOST_ENV, DEFAULT_OLLAMA_HOST),
        "model_id": os.environ.get(OLLAMA_MODEL_ENV, DEFAULT_OLLAMA_MODEL),
        "temperature": temperature,
    }


def create_model(model_config: dict | None = None):
    """Create a Strands model instance for the configured provider.

    This is the single place in the codebase where a model provider is chosen.
    Supported providers:

      - "ollama" (default): local model served by Ollama, no cloud access.
      - "groq": free hosted inference through Groq's OpenAI-compatible
        endpoint (no OpenAI account or subscription involved).
      - "gemini": free hosted inference through Google's OpenAI-compatible
        endpoint.
      - "bedrock": Amazon Bedrock, only when explicitly selected.

    Hosted providers reuse Strands' OpenAI-compatible provider, so the agent
    loop, tool calling, and orchestration stay identical across environments.

    Raises RuntimeError with an actionable message when a provider is
    requested but its dependency or API key is missing. Missing keys never
    trigger an automatic switch to another provider.
    """
    cfg = model_config or get_model_config()
    provider = cfg.get("provider", DEFAULT_PROVIDER)
    temperature = float(cfg.get("temperature", DEFAULT_TEMPERATURE))

    if provider == "bedrock":
        from strands.models import BedrockModel

        return BedrockModel(
            model_id=cfg.get("model_id", DEFAULT_BEDROCK_MODEL),
            temperature=temperature,
        )

    if provider in HOSTED_PROVIDERS:
        try:
            from strands.models.openai import OpenAIModel
        except ImportError as e:
            raise RuntimeError(
                "The OpenAI-compatible model provider is not installed. "
                "Run: python -m pip install \"strands-agents[openai]\"."
            ) from e

        api_key = (cfg.get("api_key") or "").strip()
        if not api_key:
            key_env = GROQ_API_KEY_ENV if provider == "groq" else GEMINI_API_KEY_ENV
            raise RuntimeError(
                f"Provider '{provider}' requires a free API key. "
                f"Set {key_env} in your environment (locally) or in Streamlit "
                "Secrets (hosted). ResolveNexa AI never falls back to a "
                "different provider automatically."
            )

        base_url = GROQ_BASE_URL if provider == "groq" else GEMINI_OPENAI_BASE_URL
        model_id = cfg.get("model_id") or (
            DEFAULT_GROQ_MODEL if provider == "groq" else DEFAULT_GEMINI_MODEL
        )

        params = {
            "temperature": temperature,
            "max_tokens": get_max_tokens(),
        }
        if _gpt_oss_stop_tokens_enabled(model_id):
            params["stop"] = list(GPT_OSS_STOP_SEQUENCES)

        client_args = {"api_key": api_key, "base_url": base_url}

        try:
            return OpenAIModel(
                client_args=client_args,
                model_id=model_id,
                params=params,
            )
        except TypeError:
            return OpenAIModel(client_args=client_args, model_id=model_id)

    host = cfg.get("host", DEFAULT_OLLAMA_HOST)
    model_id = cfg.get("model_id", DEFAULT_OLLAMA_MODEL)

    try:
        from strands.models.ollama import OllamaModel
    except ImportError as e:
        raise RuntimeError(
            "The Ollama model provider is not installed. "
            "Run: python -m pip install \"strands-agents[ollama]\" "
            "(and start Ollama with `ollama serve`)."
        ) from e

    try:
        return OllamaModel(
            host=host,
            model_id=model_id,
            temperature=temperature,
            keep_alive="15m",
        )
    except TypeError:
        # Older SDK versions may not accept every keyword.
        return OllamaModel(host=host, model_id=model_id)


# Deterministic routing correction applied after parsing. Small models
# occasionally return the generic "disputes" routing even when the category
# maps to a specialist queue under the agent's own guidelines.
CATEGORY_ROUTING = {
    "fraud_claim": "fraud_and_security",
    "unauthorized_transaction": "fraud_and_security",
    "identity_theft": "fraud_and_security",
    "account_takeover": "fraud_and_security",
    "credit_reporting_error": "credit_services",
    "credit_limit_dispute": "credit_services",
    "loan_servicing_problem": "credit_services",
    "interest_rate_dispute": "credit_services",
    "account_access_issue": "account_services",
    "account_closure": "account_services",
    "statement_error": "account_services",
    "wrong_balance": "account_services",
    "fee_dispute": "billing_and_fees",
    "overcharge": "billing_and_fees",
    "late_fee": "billing_and_fees",
    "hidden_fee": "billing_and_fees",
    "incorrect_charge": "billing_and_fees",
}


class ComplaintsAgentLogic:
    """Core logic for processing customer complaints using a Strands agent.

    Used by both the local @tool wrapper (supervisor in-process) and
    the remote MCP server (standalone deployment).
    """

    def __init__(self, model_config: dict | None = None):
        """Initialize the complaints agent with model configuration.

        Args:
            model_config: Optional provider configuration dict (see get_model_config).
                Defaults to the environment-resolved configuration, which uses a
                local Ollama model unless RESOLVENEXA_MODEL_PROVIDER=bedrock.
        """
        self.model_config = model_config or get_model_config()
        self.model = create_model(self.model_config)
        self.agent = Agent(
            model=self.model,
            system_prompt=COMPLAINTS_AGENT_SYSTEM_PROMPT,
        )

    def process(self, transcript: str, matched_criteria: list[str] | None = None) -> ComplaintResponse:
        """Process a complaint transcript and return a structured response.

        Args:
            transcript: The customer call transcript containing the complaint.
            matched_criteria: Optional list of complaint criteria keywords that matched.

        Returns:
            A ComplaintResponse with severity, category, actions_taken, and next_steps.
        """
        if matched_criteria is None:
            matched_criteria = []

        prompt = self._build_prompt(transcript, matched_criteria)
        response = self.agent(prompt)
        return self._parse_response(str(response))

    def _build_prompt(self, transcript: str, matched_criteria: list[str]) -> str:
        """Build the prompt for the agent from transcript and criteria."""
        criteria_str = ", ".join(matched_criteria) if matched_criteria else "None specified"
        return f"""Analyze the following customer complaint and provide your assessment.

Transcript:
{transcript}

Matched Complaint Criteria: {criteria_str}

Provide your assessment in readable markdown, then include the structured JSON code block at the end."""

    def _parse_response(self, response_text: str) -> ComplaintResponse:
        """Parse the agent response into a ComplaintResponse object."""
        parsed = parse_agent_response(response_text)

        severity = parsed.get("severity", "medium")
        if severity not in ["low", "medium", "high", "critical"]:
            severity = "medium"

        category = parsed.get("category", "general_complaint")
        routing_group = parsed.get("routing_group", "disputes")

        normalized = routing_group.strip().lower()
        category_key = str(category).strip().lower()
        if category_key in CATEGORY_ROUTING:
            normalized = CATEGORY_ROUTING[category_key]
        routing_group = normalized
        actions_taken = parsed.get("actions_taken", [])
        next_steps = parsed.get("next_steps", [])

        if not actions_taken:
            actions_taken = ["Complaint logged for review"]
        if not next_steps:
            next_steps = ["Follow up with customer"]

        if not isinstance(actions_taken, list):
            actions_taken = [actions_taken]
        if not isinstance(next_steps, list):
            next_steps = [next_steps]

        return ComplaintResponse(
            severity=severity,
            category=category,
            routing_group=routing_group,
            actions_taken=actions_taken,
            next_steps=next_steps,
        )
