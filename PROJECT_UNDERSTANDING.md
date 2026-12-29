# PROJECT_UNDERSTANDING.md — ResolveNexa AI

Analysis of the downloaded repository (an AWS Bedrock AgentCore demo called "Complaints Analysis") and the plan to turn it into **ResolveNexa AI**, a local-first agentic complaint management product.

Written in simple English. Based on a full read of every source file in the repository.

---

## 1. What business problem does the existing project solve?

Enterprises (the demo targets banks and financial institutions) receive large volumes of customer call transcripts. Every transcript must be triaged manually:

- Is this interaction a complaint or just a normal inquiry?
- If it is a complaint, how severe is it?
- Which internal team should own it (billing, fraud, credit services, account services, escalations, disputes)?
- What actions should be taken, and should a human approve them before anything executes?

The existing project automates this triage with two cooperating AI agents. A supervisor classifies the interaction, and a specialist agent produces severity, category, routing, actions taken, and next steps. A human approval gate sits between the recommendation and the (mocked) execution of actions.

---

## 2. How does the complete application work?

End-to-end flow (local mode):

1. The user opens the Streamlit app (`streamlit_app.py` → `src/complaint_system/ui/app.py`) at `http://localhost:8501`.
2. Input options in the sidebar:
   - Upload a `.txt` call transcript.
   - Play one of two built-in demo conversations (a billing-dispute complaint and a routine account inquiry) that are typed out turn by turn with simulated delays.
3. The UI loads classification criteria from `config/complaint_criteria.json` (keywords, negative sentiment indicators, severity thresholds) via `ConfigurationLoader`.
4. The transcript goes to the **Supervisor Agent** — a Strands `Agent` backed by a Bedrock Claude model. Its system prompt embeds the keywords and sentiment indicators as supporting signals, and instructs it to answer with strict JSON (`classification`, `matched_criteria`, `reasoning`).
5. If the supervisor classifies the transcript as a complaint, it must call its `complaints_agent` tool:
   - **Local mode:** the tool is a Strands `@tool` function (`src/complaint_system/agents/complaints_agent.py`) that delegates to `ComplaintsAgentLogic` in `shared/complaints/agent_logic.py`.
   - **Deployed mode:** the supervisor is given an MCP client instead, pointing at a Complaints Agent MCP server hosted on AWS AgentCore Gateway (`COMPLAINTS_AGENT_ENDPOINT` + Streamlit sidebar toggle "Use AgentCore deployment").
6. The **Complaints Agent** is a second Strands `Agent` with its own system prompt (severity guidelines, routing group rules, markdown + trailing JSON block format). It returns severity, category, routing group, actions taken, and next steps.
7. Both agent outputs pass through defensive JSON parsers (`shared/parsing/json_parser.py` and `src/complaint_system/utils/json_parser.py`) that extract JSON from markdown fences, brace matching, tool-call inputs vs. classification outputs, and tool results in the agent message history. If parsing fails, the supervisor has a fallback path that calls the complaints tool directly and parses its result.
8. The UI renders three panels: **Customer Conversation** (the transcript), **Agent Evaluation** (streamed supervisor output, then streamed/summary complaints output, then a routing + severity result card), and **Agent Actions**.
9. For complaints, a **human-in-the-loop approval gate** appears. Only after "Approve" does the Actions panel replay a sequence of mocked REST calls (classify, resolve routing group, search cases, create case, create ticket, optionally escalate for high/critical severity, update status). These API calls are simulated in `ui/actions.py`; no real case management system exists.
10. History is kept in Streamlit session state only. There is no database, no file persistence, and no login.

Deployed mode adds AWS hosting: the supervisor runs as an AgentCore Runtime container (root `agent.py` + root `Dockerfile`), and the complaints agent runs as an MCP server on AgentCore Gateway (`agents/complaints-agent/` + its own Dockerfile). CDK stacks in `infra/` create only the IAM execution roles those deployments need.

Mermaid view of the current system:

```mermaid
flowchart TD
    U[User] --> UI[Streamlit UI - upload / demo conversation]
    UI --> CFG[config/complaint_criteria.json<br/>keywords, sentiment, thresholds]
    CFG --> SUP
    UI --> SUP[Supervisor Agent<br/>Strands Agent + BedrockModel<br/>classify complaint / non_complaint]
    SUP -->|complaint + tool call| TOOL[complaints_agent @tool<br/>local mode]
    SUP -->|optional MCP over HTTP| GW[Complaints Agent MCP server<br/>AgentCore Gateway - deployed mode]
    TOOL --> LOGIC[ComplaintsAgentLogic<br/>Strands Agent + BedrockModel]
    GW --> LOGIC
    LOGIC --> RESP[ComplaintResponse<br/>severity, category, routing, actions, next steps]
    SUP --> PARSE[Defensive JSON parsers]
    RESP --> PARSE
    PARSE --> AR[AgentResponse]
    AR --> EVAL[Agent Evaluation panel]
    AR --> APPROVE{Human approval gate}
    APPROVE -->|Approved| ACT[Agent Actions panel<br/>mocked REST calls]
    APPROVE -->|Dismissed| ACTX[No actions taken]
```

---

## 3. How many agents are implemented?

**Two real agents:**

1. **Supervisor Agent** (`src/complaint_system/agents/supervisor_agent.py`, plus a streaming twin in `src/complaint_system/ui/streaming.py`).
2. **Complaints Agent** (`shared/complaints/agent_logic.py`, exposed three ways: local `@tool` wrapper, MCP server in `agents/complaints-agent/src/complaints_agent_mcp/mcp_server.py`, and an AgentCore entrypoint wrapper).

Everything else is plumbing: models, parsers, config, UI renderers, and a mocked "agent actions" API log (not an agent).

---

## 4. Responsibilities of each agent

**Supervisor Agent**

- Reads the full transcript and judges customer intent and tone.
- Classifies the interaction as `complaint` or `non_complaint`, using the configurable keywords and sentiment indicators as supporting signals, not as the sole basis.
- Lists which criteria matched and gives a mandatory 2–3 sentence reasoning.
- Routes complaints to the Complaints Agent by calling its tool (`complaints_agent`) with the transcript and matched criteria.
- Produces the final `AgentResponse` (classification, summary, complaint record, complaint response).

**Complaints Agent**

- Analyzes a confirmed complaint transcript.
- Assigns severity (`low` / `medium` / `high` / `critical`) per written guidelines.
- Categorizes the complaint type (e.g., fee dispute, unauthorized transaction, credit reporting error).
- Maps category to a routing group (`fraud_and_security`, `credit_services`, `account_services`, `billing_and_fees`, `escalations`, `disputes`).
- Lists actions taken and next steps.
- Returns a structured `ComplaintResponse`; invalid values are sanitized to safe defaults by `_parse_response`.

---

## 5. Frameworks, models and tools used

| Component | Technology |
|---|---|
| Agent framework | Strands Agents SDK (`strands`, `@tool`, tool-calling agent loop, streaming callbacks) |
| Model provider | Amazon Bedrock via `strands.models.BedrockModel`, default `us.anthropic.claude-sonnet-4-6`, temperature 0.0, configurable by `BEDROCK_MODEL_ID` / `BEDROCK_TEMPERATURE` |
| Agent-to-agent protocol | Local: Strands tool call. Deployed: MCP (Model Context Protocol) using `mcp` Python SDK, streamable HTTP transport |
| AWS hosting | Bedrock AgentCore Runtime (supervisor container) and AgentCore Gateway (complaints MCP server), via `bedrock-agentcore` SDK `BedrockAgentCoreApp` entrypoints |
| Infrastructure | AWS CDK (`infra/app.py`, two stacks) creating IAM execution roles with Bedrock invoke and ECR pull permissions |
| Frontend | Streamlit (multipanel layout, session state, streaming placeholders, approval gate) |
| Packaging | `pyproject.toml`, pip editable install, Docker multi-stage builds |
| Observability | OpenTelemetry explicitly disabled (`OTEL_SDK_DISABLED=true`) to avoid conflicts with Streamlit |
| Data | JSON config (`complaint_criteria.json`), one sample transcript, two in-code demo conversations, all synthetic |

Notable details found during the read:

- The `severity_thresholds` block in the config is loaded and validated but **never used** by any agent — severity is decided by the LLM prompt alone.
- JSON parsing exists in two layers on purpose: a shared generic extractor and a supervisor-specific layer that scores candidate JSON blocks to avoid confusing tool-call inputs with classification outputs.
- The README says agents deploy with `agentcore deploy`, but no `agentcore.yaml` configuration file exists in the repository. Deployed mode would need that file created first; it is irrelevant to our local plan.
- Strands is imported in two ways: agents import `from strands.models import BedrockModel` (used by the current code) and the tool decorator uses `from strands import tool`. Model classes are swappable per provider, which is the key hook for the local conversion.

---

## 6. Which components currently depend on AWS?

1. **Model invocation for both agents** — `BedrockModel` requires valid AWS credentials and Bedrock model access. This is the only AWS dependency in local mode.
2. **AgentCore Runtime** — hosts the supervisor agent container in deployed mode (root `agent.py`, root `Dockerfile`).
3. **AgentCore Gateway** — hosts the complaints agent MCP server in deployed mode (`agents/complaints-agent/`).
4. **`bedrock-agentcore` SDK import** — both AgentCore entrypoint files import `BedrockAgentCoreApp` at module import time; the package is also a hard dependency in `pyproject.toml` even for purely local runs.
5. **CDK infrastructure** — IAM roles, ECR image pull permissions (deployed mode only).
6. **MCP streamable HTTP client** — the supervisor and the streaming UI create `MCPClient` against an AgentCore endpoint URL when configured.
7. **Streamlit sidebar toggle** — "Use AgentCore deployment" plus endpoint URL input.

There is no AWS storage, queue, or database usage. No secrets beyond AWS credentials are involved.

---

## 7. Which AWS components can be replaced with local alternatives?

| AWS component | Local replacement | Effort |
|---|---|---|
| Bedrock Claude model | Ollama running a lightweight local LLM, accessed through Strands' Ollama/OpenAI-compatible model provider (Ollama exposes an OpenAI-compatible API on `http://localhost:11434`) | Small, contained model-creation code |
| AgentCore Runtime (supervisor hosting) | Already unnecessary — local mode runs the supervisor in-process inside Streamlit | None |
| AgentCore Gateway (complaints MCP hosting) | In-process Strands tool call (already implemented) and, if we want to keep a genuine MCP path, a locally run MCP server over stdio/streamable HTTP | None for the tool path; small for optional local MCP |
| CDK / IAM / ECR | Not needed at all locally; keep the folder untouched but never deploy | None |
| AgentCore SDK dependency | Make the import optional/guarded so a local-only install does not require `bedrock-agentcore` | Small |
| MCP HTTP client to AgentCore | Point the same client at a local MCP server URL if we run one; otherwise unused | None |

---

## 8. Can the existing agents and orchestration logic run locally?

Yes, with one change. The repository already ships a fully local execution path: Streamlit → in-process Supervisor Agent → `complaints_agent` tool → `ComplaintsAgentLogic`, with no AWS deployment required. The single blocker is that both agents construct a `BedrockModel`, so even local mode fails without AWS credentials and Bedrock access. Swapping the model provider to a local Ollama-backed model removes the last AWS dependency while keeping the Strands agent loop, tool calling, streaming callbacks, and orchestration exactly as they are.

---

## 9. Components reusable without modification

- All data models: `Serializable`, `ComplaintCriteria`, `Complaint`, `ComplaintResponse`, `AgentResponse` (both `shared/models/` and `src/complaint_system/models/`).
- All JSON parsing layers (`shared/parsing/json_parser.py`, `src/complaint_system/utils/json_parser.py`) — these are provider-agnostic and especially valuable because small local models produce less tidy output.
- Configuration loading and validation (`src/complaint_system/config/loader.py`) and `config/complaint_criteria.json`.
- The agent system prompts (supervisor classification rules, complaints severity/routing guidelines) — they contain the business logic and are model-agnostic.
- The `@tool` complaints wrapper and the supervisor orchestration/fallback logic.
- The complaints agent logic class structure (`shared/complaints/agent_logic.py`), except the `BedrockModel` construction line.
- The entire UI kit: panel layout, conversation/evaluation/actions renderers, streaming handlers, session state, approval gate, conversation simulator, and both demo conversations.
- Sample transcript and Docker files (Docker stays useful later for optional containerized runs; not needed on Windows localhost).

---

## 10. Modifications required for local execution

1. **Model provider swap.** Create a small model factory (for example `get_model()` in the shared logic) that returns an Ollama-backed Strands model when `RESOLVENEXA_MODEL_PROVIDER=ollama`, falling back to Bedrock only if explicitly requested. Update the three places that construct `BedrockModel`: `shared/complaints/agent_logic.py`, `src/complaint_system/agents/supervisor_agent.py`, `src/complaint_system/ui/streaming.py`.
2. **Make AWS imports lazy/optional.** Guard `bedrock_agentcore` imports in the two entrypoint wrappers, or leave those files untouched and simply not install the SDK for local runs, with `pyproject.toml` moving it to an optional extra (`[project.optional-dependencies] aws`).
3. **Environment configuration.** Replace Bedrock env vars with Ollama settings (`OLLAMA_HOST`, `OLLAMA_MODEL`, temperature) in `.env.example` and the model-config helper.
4. **Small-model robustness.** Choose a model that supports tool calling (required for genuine supervisor → complaints routing). Keep prompts strict about JSON; the existing parsers already tolerate messy output. Optionally lower streaming expectations, since local small models stream slower than Claude.
5. **Product shell.** Convert the single-page app into a small multipage Streamlit app: landing/branding page, interactive demo (the current three-panel workspace), results dashboard backed by SQLite or JSON logs, about/contact/privacy pages, and an expanded library of synthetic sample complaints (banking, insurance, IT enterprise scenarios).
6. **Persistence (new, optional).** Add a tiny SQLite store (complaints table: timestamp, transcript, classification, severity, category, routing, actions, approval status) so the dashboard shows real session history. Nothing persistent exists today.
7. **Rebranding.** Rename UI titles, page config, labels to ResolveNexa AI; remove the AgentCore sidebar toggle or relabel it as an advanced option.
8. **Dependencies.** Local requirements: `strands-agents`, `strands-agents-tools`, `streamlit`, plus an Ollama client dependency; drop `aws-cdk-lib` and `bedrock-agentcore` from the local install path.
9. **Documentation.** Add the six remaining required documents and keep license attribution intact.

---

## Limitations created by removing AgentCore and Bedrock

- **No managed scaling or availability.** Everything runs in one Python process on one laptop; concurrent users are not supported (fine for an MVP demo).
- **No managed observability.** AgentCore provides deployment metrics/traces; locally we rely on Streamlit logs and the actions panel. OpenTelemetry is already disabled in this repo.
- **No server-side memory service.** AgentCore Memory (not actually used by this repo) would give cross-session conversation memory; without it, history lives in the browser session and the SQLite table we add.
- **MCP over managed gateway is lost.** In-process tool calling preserves genuine tool use and orchestration (the supervisor still decides to call the complaints tool), but the network-isolated MCP deployment pattern disappears. A local MCP server can restore the pattern if wanted.
- **Model quality drops.** A 3B–8B local model will classify and route simple complaints well but will reason less sharply than Claude Sonnet, may occasionally emit malformed JSON (mitigated by the existing parsers and safe defaults), and will respond slower on CPU. Tool-calling reliability must be verified per model; the supervisor's direct fallback call to the complaints tool already covers missed tool calls.
- **Mocked actions remain mocked.** The "Agent Actions" REST sequence is a simulation; connecting a real ticketing system is out of scope for the MVP.

---

## Licensing and attribution

- The repository is licensed **MIT No Attribution (MIT-0)**, copyright Amazon.com, Inc. or its affiliates (`LICENSE`), with a `NOTICE` file naming the sample complaint classification agent.
- MIT-0 permits use, modification, and redistribution, including commercial use, without requiring source attribution. We will nevertheless preserve the original `LICENSE` and `NOTICE` files, add a short attribution note in the ResolveNexa AI README stating the product is derived from Amazon's sample complaint classification agent under MIT-0, and keep Strands SDK and Streamlit license notices acknowledged. All customer data in demos stays synthetic.

---

## Bottom line

The repository is unusually well suited to a zero-AWS conversion: a complete local mode already exists, agent orchestration and tool calling live in provider-agnostic Strands code, and the only hard AWS dependency in that mode is the Bedrock model construction. The realistic effort is a contained model-provider swap plus a Streamlit multipage product shell, SQLite dashboard, and documentation — achievable within the 24–48 hour MVP window.
