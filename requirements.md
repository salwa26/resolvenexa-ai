# requirements.md — ResolveNexa AI

## 1. Vision

Turn the downloaded AWS AgentCore complaint-analysis demo into **ResolveNexa AI**, a small, functional agentic AI business product that solves complaint and grievance triage for banks, insurance companies, and IT enterprises — running entirely free and local on a Windows laptop, with a hosted demonstration path for public showcasing.

## 2. Stakeholders and users

- **Complaint handling teams** — triage transcripts faster and consistently.
- **Team leads / risk officers** — visibility of severity, routing, and approval outcomes.
- **Prospects visiting the public site** — understand the product and try a safe demo.
- **The owner (solo builder)** — zero recurring infrastructure cost.

## 3. Business rules

- A transcript is classified as `complaint` or `non_complaint` with mandatory reasoning and matched criteria.
- Complaints receive severity (`low|medium|high|critical`), a category, and a routing group (`fraud_and_security`, `credit_services`, `account_services`, `billing_and_fees`, `escalations`, `disputes`).
- Every complaint recommendation passes a **human approval gate** before the actions panel executes (mocked API calls).
- Classification criteria are configurable via `config/complaint_criteria.json`.
- Only synthetic customer data appears anywhere in the product.

## 4. Functional requirements

| ID | Requirement |
|---|---|
| FR-1 | SaaS-style landing page with product name, problem statement, and solution description |
| FR-2 | Interactive AI demonstration page (the agent workspace) |
| FR-3 | Complaint text input via paste/upload and transcript `.txt` upload |
| FR-4 | Supervisor Agent performs classification and routing decisions |
| FR-5 | Complaint Analysis Agent returns category, severity, routing, actions, next steps |
| FR-6 | Human-in-the-loop approval gate before any action executes |
| FR-7 | Results dashboard with severity, routing, category, and approval statistics |
| FR-8 | Sample complaint library covering banking, insurance, and IT enterprise scenarios |
| FR-9 | About page, Contact page, and Privacy policy page |
| FR-10 | Live Mode uses a local LLM through Ollama; no cloud model calls |
| FR-11 | Demonstration Mode runs the full workflow with scripted outputs and clear labeling |
| FR-12 | Results persist locally (SQLite) to power the dashboard |
| FR-13 | Responsive, professional Streamlit interface usable on desktop widths |

## 5. Non-functional requirements

| ID | Requirement |
|---|---|
| NFR-1 | Zero AWS usage: no CDK/Terraform deployments, no Bedrock calls, no AgentCore |
| NFR-2 | Zero recurring infrastructure cost on localhost; only cost is the domain |
| NFR-3 | Runs on the target laptop: Intel i5-8365U, 16 GB RAM, integrated graphics, CPU-only inference |
| NFR-4 | Python 3.10+ and Windows PowerShell workflow supported |
| NFR-5 | Open-source stack only: Strands Agents SDK (Apache-2.0), Streamlit, Ollama models |
| NFR-6 | No credentials or secrets committed to the repository |
| NFR-7 | Deterministic parsing with safe defaults so malformed model output never crashes the app |
| NFR-8 | MVP buildable and understandable within 24–48 hours |

## 6. Constraints and scope boundaries

- Strands remains the agent framework; no rewrite to another orchestration library.
- The "Agent Actions" REST sequence stays mocked for the MVP.
- AgentCore Runtime/Gateway/Memory managed services are not replaced by equivalents; their roles are covered by in-process execution, session state, and SQLite (see design.md limitations).
- Streamlit Community Cloud is used only for the Demonstration Mode build; it never reaches the user's localhost Ollama.
- Out of scope: authentication, multi-tenancy, real ticketing integrations, non-English transcripts.

## 7. Acceptance criteria

1. `streamlit run streamlit_app.py` opens the ResolveNexa AI landing page on `http://localhost:8501` with all six pages reachable.
2. In Live Mode with Ollama running, submitting the late-fee sample produces a complaint classification with severity, category, routing, and reasoning, and the approval gate appears.
3. Approving a complaint populates the Actions panel and updates the Dashboard.
4. In Demonstration Mode (`RESOLVENEXA_MODE=demo`), the same flow works with no Ollama process running, with a visible "Demonstration Mode" label.
5. `scripts/test_complaints_agent.py` and `scripts/test_supervisor_agent.py` run successfully from the repo root.
6. No AWS SDK package is required for the local install (`pip install -e .` succeeds without the `aws`, `mcp`, or `infra` extras).
7. LICENSE, NOTICE, and README attribution are preserved; `.env`, `*.db` are git-ignored.
