# tasks.md — ResolveNexa AI implementation checklist

Status legend: [x] done in this codebase, [ ] remaining owner action.

## Phase 1 — Repository analysis

- [x] Read README, source, agents, UI, models, config, infra, license (see PROJECT_UNDERSTANDING.md)
- [x] Answer the ten analysis questions and document AWS dependencies
- [x] Write PROJECT_UNDERSTANDING.md with Mermaid diagram and license attribution

## Phase 2 — Local architecture conversion

- [x] Add model provider factory (`get_model_config`, `create_model`) with Ollama default
- [x] Replace `BedrockModel` construction in Complaints Agent logic, Supervisor Agent, and streaming UI agent
- [x] Re-export factory helpers from shared package and MCP module
- [x] Move AWS dependencies (`bedrock-agentcore`, Bedrock extra, CDK) into optional extras (`aws`, `mcp`, `infra`)
- [x] Rewrite `.env.example` for local Ollama configuration
- [x] Keep Strands agent loop, tool calling, streaming, and fallback path unchanged

## Phase 3 — Product shell

- [x] SQLite store module (`src/complaint_system/store.py`) with interactions table, approval updates, stats
- [x] Demonstration Mode agent (`src/complaint_system/agents/demo_agent.py`) mirroring the supervisor API
- [x] Synthetic sample library (`src/complaint_system/sample_data.py`) — banking, insurance, IT, incl. non-complaints
- [x] Landing page in `streamlit_app.py` with branding, problem/solution, page navigation
- [x] Workspace page (`pages/1_Live_Demo.py`) wired to live/demo modes, sample library sidebar, store recording
- [x] Dashboard page (`pages/2_Dashboard.py`) with metrics, charts, interaction log
- [x] Samples, About, Contact, Privacy pages (`pages/3–6_*.py`)
- [x] Git-ignore local database files

## Phase 4 — Local testing enablement

- [x] Per-agent test scripts (`scripts/test_complaints_agent.py`, `scripts/test_supervisor_agent.py`)
- [x] LOCAL_SETUP.md with Windows venv, Ollama, model selection, run and troubleshooting steps

## Phase 5 — Deployment preparation

- [x] DEPLOYMENT_GUIDE.md covering Streamlit Community Cloud (Demo Mode), secrets handling, and domain connection
- [x] COST_ESTIMATION.md with domain and hosting costs

## Phase 6 — Hosted live inference (Groq free tier)

- [x] Compare free hosted providers (Groq, Gemini, OpenRouter, Cerebras) and select Groq; document rationale and limits in design.md
- [x] Extend `create_model()` with `groq` (primary) and `gemini` (secondary) providers using Strands' OpenAI-compatible provider; local Ollama default unchanged
- [x] Add per-request output token clamp (`RESOLVENEXA_MAX_TOKENS`) and optional GPT-OSS stop-token safety switch
- [x] Add usage guards (`src/complaint_system/guards.py`): SQLite daily request/token budgets below Groq's free caps, per-session run cap, 429 marker
- [x] Add Streamlit Secrets bridge (`src/complaint_system/secrets_bridge.py`) copying hosted configuration into environment variables
- [x] Wire hosted mode into the workspace: provider-aware sidebar badge with remaining daily budget, missing-key warning, budget authorization before each live run, labelled "Continue in Demonstration Mode" / "Retry live analysis" notice on exhaustion or 429, and provider-labelled dashboard records
- [x] Add `strands-agents[openai]` to core dependencies so hosted installs get the client automatically
- [x] Update design.md, DEPLOYMENT_GUIDE.md, COST_ESTIMATION.md, LOCAL_SETUP.md, and .env.example for the hosted path

## Owner follow-ups (not code)

- [ ] Purchase `resolvenexa.com` at a registrar (~US$11–15/year; see COST_ESTIMATION.md)
- [ ] Create the public GitHub repository and push this codebase (never commit `.env` or `*.db`)
- [ ] Replace placeholder contact emails (`hello@resolvenexa.com`, etc.) with real addresses
- [ ] Deploy the live hosted app to Streamlit Community Cloud (Groq free tier via Secrets) and verify both agents perform real inference
- [ ] Create the free Groq API key (console.groq.com, no card) and confirm current limits on the console's limits page before launch
- [ ] Host the landing page (GitHub Pages or Cloudflare Pages) and point domain DNS at it
- [ ] Optional: run the acceptance checklist in requirements.md on localhost first

## Optional future work (explicitly out of MVP)

- [ ] Local MCP server to restore the MCP deployment pattern for demonstrations
- [ ] Use `severity_thresholds` as a deterministic cross-check of Live Mode severity
- [ ] Real case-management integration behind the Actions panel
- [ ] Authentication and multi-tenant workspaces
