# design.md — ResolveNexa AI

## 1. Architecture overview

ResolveNexa AI keeps the original two-agent Strands architecture and removes every AWS dependency from the local path. The single architectural seam is a model provider factory: agents receive whichever model object the environment selects, and everything downstream (agent loop, tool calling, streaming, parsing, approval) is unchanged.

### End-to-end architecture (Mermaid)

```mermaid
flowchart TD
    subgraph Browser[User's browser]
        UI[Streamlit multipage app<br/>localhost:8501]
    end

    subgraph LocalApp[ResolveNexa AI - local Python process]
        HOME[Landing page<br/>branding, problem, solution]
        WORK[Workspace page<br/>transcript input, streaming panels]
        DASH[Dashboard page<br/>severity, routing, approvals]
        SAMPLES[Samples page<br/>synthetic library]
        STATIC[About / Contact / Privacy pages]

        SUP[Supervisor Agent<br/>Strands Agent]
        TOOL[complaints_agent @tool]
        LOGIC[Complaints Agent<br/>ComplaintsAgentLogic - Strands Agent]
        DEMO[DemoSupervisorAgent<br/>rule-based, labelled]
        PARSE[Defensive JSON parsers]
        STORE[(SQLite store<br/>resolvenexa.db)]
        CRITERIA[complaint_criteria.json]

        FACTORY[Model provider factory<br/>Ollama default / Bedrock optional]
    end

    subgraph LocalInfra[Free local infrastructure]
        OLLAMA[Ollama server<br/>127.0.0.1:11434<br/>qwen2.5:3b-instruct]
    end

    subgraph Cloud[Streamlit Community Cloud - live hosted agents]
        SEC[st.secrets: GROQ_API_KEY,<br/>RESOLVENEXA_MODEL_PROVIDER=groq]
        BRIDGE[Secrets bridge<br/>secrets -> os.environ]
        BRIDGE --> FACTORY
        GUARD[Usage guards<br/>daily request/token budgets,<br/>session cap, max_tokens clamp]
        GUARD --> WORK
    end

    subgraph HostedInfra[Free hosted inference - no card, no billing]
        GROQ[Groq OpenAI-compatible endpoint<br/>gpt-oss-120b free tier]
        GEMINI[Google Gemini OpenAI-compatible endpoint<br/>optional secondary]
    end

    FACTORY --> GROQ
    FACTORY --> GEMINI

    subgraph DomainLayer[Public site]
        DOMAIN[resolvenexa.com DNS<br/>A/CNAME to landing host]
        LANDING[Free landing page host<br/>GitHub Pages / Cloudflare Pages]
    end

    DOMAIN --> LANDING
    LANDING -->|link / redirect| SCC[Streamlit app URL]

    UI --> HOME
    UI --> WORK
    UI --> DASH
    UI --> SAMPLES
    UI --> STATIC

    CRITERIA --> SUP
    WORK -->|Live Mode| SUP
    WORK -->|Demo Mode| DEMO
    SUP -->|tool call: complaint confirmed| TOOL
    TOOL --> LOGIC
    FACTORY --> SUP
    FACTORY --> LOGIC
    OLLAMA --> FACTORY
    SUP --> PARSE
    LOGIC --> PARSE
    PARSE --> AR[AgentResponse + ComplaintResponse]
    AR -->|complaint| GATE{Human approval gate}
    GATE -->|Approved| ACTIONS[Agent Actions panel<br/>mocked case/ticket API log]
    GATE -->|Dismissed| CLOSED[Marked dismissed]
    AR --> STORE
    GATE --> STORE
    STORE --> DASH

    DOMAIN --> LANDING
    LANDING -->|link / redirect| SCC
```

## 2. Component design

### 2.1 Model provider factory (`shared/complaints/agent_logic.py`)

- `get_model_config()` reads `RESOLVENEXA_MODEL_PROVIDER` (`ollama` default; free hosted providers `groq` primary and `gemini` secondary; `bedrock` optional), plus provider-specific model/key variables and temperature.
- `create_model()` returns a Strands model object: `OllamaModel(host=..., model_id=..., temperature=..., keep_alive="15m")` locally; `OpenAIModel(client_args={"api_key", "base_url"}, model_id, params)` for Groq (`https://api.groq.com/openai/v1`) and Gemini (`https://generativelanguage.googleapis.com/v1beta/openai/`) hosted paths; `BedrockModel` only when explicitly selected. Hosted requests clamp output tokens via `RESOLVENEXA_MAX_TOKENS` (default 700) and can apply the documented GPT-OSS stop-token workaround when `RESOLVENEXA_GPT_OSS_STOP_TOKENS=true`.
- Every agent construction site (`ComplaintsAgentLogic`, `SupervisorAgent._create_agent`, `StreamingSupervisorAgent._create_agent_with_streaming`) calls this factory. No other code knows which provider is in use. A hosted provider with a missing key raises a clear error; there is never an automatic switch to another (potentially paid) provider.

### 2.2 Agents (unchanged orchestration)

- **Supervisor Agent**: classification system prompt built from criteria JSON; strict JSON response contract; must call the `complaints_agent` tool for complaints. Fallback: if parsing finds no tool result, the supervisor wrapper calls the complaints tool directly — this covers small local models that skip tool calls (the Strands Ollama provider cannot force a tool call).
- **Complaints Agent**: severity/category/routing prompt with markdown plus trailing JSON block; `_parse_response` sanitizes to safe defaults.

### 2.3 Demonstration Mode (`src/complaint_system/agents/demo_agent.py`)

- `DemoSupervisorAgent` mirrors the real API (`process_transcript(transcript) -> AgentResponse`) using keyword/sentiment matching for classification and rule tables for category, routing, and severity (finally using `severity_thresholds` from the config).
- The workspace page labels the mode in the sidebar and in the status spinner, and streams the scripted outputs through the same panel placeholders so the UX is identical.

### 2.4 Persistence (`src/complaint_system/store.py`)

- Standard-library `sqlite3`, single table `interactions`, thread lock, path override via `RESOLVENEXA_DB_PATH`, default `resolvenexa.db` in the working directory.
- Records classification, severity, category, routing, reasoning, actions, next steps, mode, and approval status (`pending` → `approved`/`dismissed`).

### 2.5 Streamlit product shell

| Page | File | Purpose |
|---|---|---|
| Home / landing | `streamlit_app.py` | Branding, problem, solution, navigation |
| Workspace | `pages/1_Live_Demo.py` → `complaint_system.ui.app.main()` | Interactive demo: upload, conversations, sample library, streaming panels, approval gate |
| Dashboard | `pages/2_Dashboard.py` | Metrics, severity/routing/category/approval charts, interaction log |
| Samples | `pages/3_Sample_Complaints.py` | Synthetic complaint library with run buttons |
| About / Contact / Privacy | `pages/4–6_*.py` | Static content pages |

Sample library (`src/complaint_system/sample_data.py`) provides eight synthetic cases across banking, insurance, and IT enterprise, including non-complaint inquiries. The Samples page queues a case into `st.session_state["pending_transcript"]` and switches to the workspace page, which consumes it — the same mechanism used by file upload.

## 3. Data flow

1. Transcript enters via upload, demo conversation, or sample button.
2. Workspace loads criteria and constructs either `StreamingSupervisorAgent` (Live) or `DemoSupervisorAgent` (Demo).
3. Live: Strands streams tokens into the supervisor panel; on tool call, complaints output streams into the second panel. Demo: scripted texts are replayed through the same placeholders.
4. Parsers produce `AgentResponse`; complaints are stored as `pending`; the approval gate renders.
5. Approve/Dismiss updates the SQLite row and drives the Actions panel (mocked API replay).
6. Dashboard aggregates SQLite rows into metrics and charts.

## 4. Security

- No secrets in code; `.env` is git-ignored; hosted deployment stores any future provider keys only in Streamlit Secrets (TOML), never in Git.
- Local Live Mode sends transcripts only to the loopback Ollama server.
- Transcripts are rendered as text and stored locally; the SQLite file is git-ignored.

## 5. Limitations from removing AgentCore managed services

| Removed managed capability | Local stand-in | Residual limitation |
|---|---|---|
| AgentCore Runtime hosting | In-process Strands agents inside Streamlit | Single process, single machine, no autoscaling |
| AgentCore Gateway MCP hosting | In-process `@tool` call | Network-isolated MCP pattern not shown by default; optional local MCP server can restore it |
| AgentCore Memory | Streamlit session state + SQLite rows | No cross-session conversational memory |
| AgentCore observability | Streamlit logs and Actions panel | No traces/metrics beyond the app |
| Bedrock Claude Sonnet | Local Ollama model (`qwen2.5:3b-instruct`) | Slower, weaker reasoning; tool calls may occasionally be skipped (fallback path covers it) |
| Bedrock Claude Sonnet (hosted deployments) | Groq free tier (`openai/gpt-oss-120b`) via Strands OpenAI-compatible provider | Daily free-tier caps (about 100 requests/day at the time of writing); managed service outside our control |

## 5b. Hosted live inference design (Groq free tier)

Selection rationale (limits verified against provider pages in December 2026; re-verify before launch):

| Provider | Free tier | Tool calling | Notes |
|---|---|---|---|
| Groq (chosen) | ~10 requests/min, ~100 requests/day, ~8K tokens/min, ~200K tokens/day for `gpt-oss-120b`/`gpt-oss-20b`/`qwen3.8-27b`; no card | Yes, OpenAI tools format | OpenAI-compatible endpoint; very fast streaming; free tier only, no billing enabled |
| Gemini (secondary) | Reduced over 2026; Flash reported around single-digit RPM and ~20 requests/day, Flash-Lite around 15 RPM / 500 requests/day | Excellent native function calling | Same OpenAI-compatible wiring; free-tier inputs may be used for training — synthetic demo data only |
| OpenRouter free models | 20 requests/min but ~50 requests/day without paid credits | Varies; free list rotates | Rejected: quota too small, model churn |
| Cerebras | Recurring free tier ended July 2026; one-time $5 credit requires a payment method | Yes | Rejected: violates the no-card/no-paid-provisioning rule |

Mechanics:

- Both agents perform real LLM inference when hosted: the same Strands agents receive a Groq-backed model object from the factory, so the supervisor's classification and its tool call into the Complaints Agent run exactly as locally.
- `src/complaint_system/guards.py` enforces free-tier safety against the limits shown in the Groq console (for `openai/gpt-oss-120b`: 10 requests/minute, 100 requests/day, 8K tokens/minute, 200K tokens/day): a UTC-day request/token budget stored in SQLite (defaults 90 requests / 180K tokens), a per-session run cap (default 10), and per-request output clamping (`RESOLVENEXA_MAX_TOKENS`, default 700 tokens). Each transcript analysis reserves an estimated 3 requests / 6K tokens, which aligns both daily caps at roughly 30 analyses per day while staying under every provider limit.
- HTTP 429 or a spent budget never triggers an automatic fallback: the workspace shows a plain explanation plus two buttons — "Continue in Demonstration Mode" (sets an explicit session override) and "Retry live analysis". Demonstration Mode remains available at any time as the labelled fallback.
- `src/complaint_system/secrets_bridge.py` copies Streamlit Secrets (`GROQ_API_KEY`, provider/model settings, guard budgets) into environment variables at startup so the factory reads one configuration surface. Local runs without secrets are unaffected.

## 6. Model choice for the target hardware

Target machine: Intel i5-8365U (4 cores), 16 GB RAM, Intel UHD 620 (no discrete GPU), CPU-only inference.

- **Primary: `qwen2.5:3b-instruct`** (~2 GB quantized). Solid instruction following and JSON emission, adequate tool calling, workable speed on this CPU.
- Alternative for better reasoning when patience allows: `qwen2.5:7b-instruct` (~4.7 GB), expected roughly 2–4 tokens/second on this CPU — usable but slow for streaming demos.
- Avoid models above ~7B parameters on this hardware.
- Temperature stays 0.0 for deterministic classification.

## 7. Testing design

- `scripts/test_complaints_agent.py` exercises the Complaints Agent alone and validates severity values.
- `scripts/test_supervisor_agent.py` runs one complaint and one non-complaint sample through the full supervisor orchestration and prints classification, severity, routing.
- Manual acceptance checklist from requirements.md section 7 covers pages, approval flow, dashboard updates, and demo mode.
- Hosted verification: with `RESOLVENEXA_MODEL_PROVIDER=groq` and a free Groq key set, run one complaint sample end to end and confirm (1) both agents performed real inference (evaluation panels stream provider-backed output), (2) the sidebar shows the daily budget badge decremented by the per-run estimate, (3) the approval gate and dashboard still work, and (4) forcing a spent budget (`RESOLVENEXA_DAILY_REQUEST_BUDGET=1`) shows the labelled Demonstration Mode notice instead of an error.
