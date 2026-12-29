# LOCAL_SETUP.md — Run ResolveNexa AI on Windows (localhost, zero cost)

Target machine assumed: Intel i5-8365U, 16 GB RAM, integrated graphics (CPU-only inference), Windows with PowerShell.

Everything below runs on your laptop. No AWS account, credentials, or cloud services are needed.

## 1. Create the Python virtual environment

Open PowerShell in the project folder:

```powershell
cd C:\AI-Project\ResolveNexa-AI\ResolveNexa-AI

python --version          # needs 3.10, 3.11, or 3.12
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
```

If activation is blocked, allow local scripts once:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

## 2. Install project dependencies

```powershell
python -m pip install -e .
```

This installs Streamlit, Strands Agents SDK with the Ollama provider, and the shared packages — no AWS packages. Only if you later want the optional AWS paths:

```powershell
python -m pip install -e ".[aws]"      # Bedrock + AgentCore entrypoints
python -m pip install -e ".[mcp]"      # MCP client/server packages
python -m pip install -e ".[infra]"    # CDK (never deploy unless you choose to)
```

## 3. Install and configure Ollama

1. Download the Windows installer from https://ollama.com/download and run it. Ollama usually starts automatically; otherwise run `ollama serve` in a separate PowerShell window.
2. Verify the server:

```powershell
curl http://127.0.0.1:11434/api/tags
```

3. Pull the model chosen for your hardware:

```powershell
ollama pull qwen2.5:3b-instruct
```

That is the recommended default for a CPU-only laptop with 16 GB RAM. Optional heavier alternative (better reasoning, noticeably slower on CPU):

```powershell
ollama pull qwen2.5:7b-instruct
```

Then set the model name in `.env` (`OLLAMA_MODEL=qwen2.5:7b-instruct`) if you switch.

## 4. Configure the environment

Copy the template and keep the defaults (they already select the local Ollama path):

```powershell
Copy-Item .env.example .env
```

Key settings in `.env`:

```env
RESOLVENEXA_MODEL_PROVIDER=ollama
OLLAMA_HOST=http://127.0.0.1:11434
OLLAMA_MODEL=qwen2.5:3b-instruct
RESOLVENEXA_TEMPERATURE=0.0
RESOLVENEXA_MODE=live
```

Streamlit does not load `.env` automatically; the defaults above also match the code's built-in fallbacks, so simply keeping this file is enough for a standard run. To force values for one session:

```powershell
$env:OLLAMA_MODEL="qwen2.5:3b-instruct"
$env:RESOLVENEXA_MODE="live"
```

## 5. Run the application

```powershell
streamlit run streamlit_app.py
```

The browser opens at `http://localhost:8501` showing the ResolveNexa AI landing page. Use the sidebar to open:

- **Live Demo** — the interactive agent workspace
- **Dashboard** — results and approval statistics
- **Sample Complaints** — synthetic library with run buttons
- **About / Contact / Privacy**

To stop: press `Ctrl+C` in the PowerShell window.

## 6. Test the Complaints Agent on its own

```powershell
$env:PYTHONPATH="src;."
python scripts\test_complaints_agent.py
```

Expected output: the provider config (Ollama host and model), then a JSON block with severity (one of low/medium/high/critical), category, routing_group, actions_taken, and next_steps.

## 7. Test the Supervisor Agent workflow

```powershell
$env:PYTHONPATH="src;."
python scripts\test_supervisor_agent.py
```

Expected output: two blocks — the late-fee banking sample classified as a complaint with severity/category/routing, and the balance-inquiry sample classified as non-complaint. CPU inference is slow; give each case one to three minutes.

## 8. Test the complete UI workflow

1. Open **Live Demo**, click a sample from the sidebar (for example "Disputed late fee...").
2. Watch the Supervisor panel stream its reasoning, then the Complaints panel stream severity/routing.
3. When the approval gate appears, click **Approve** — the Agent Actions panel replays the mocked case/ticket sequence.
4. Open **Dashboard** — the interaction appears with severity, routing, and approval status.

## 9. Demonstration Mode (no Ollama needed)

```powershell
$env:RESOLVENEXA_MODE="demo"
streamlit run streamlit_app.py
```

The sidebar shows a clearly-labelled "Demonstration Mode" badge; classification and routing are produced by scripted rules, so the full flow works without any model running. Use this to demo the product anywhere, including Streamlit Community Cloud.

## 10. Optional: test the hosted (Groq) path locally

To rehearse the deployed configuration on your laptop before publishing:

1. Create a free key at https://console.groq.com (email sign-in, no credit card).
2. In one PowerShell session (does not touch `.env`):

```powershell
$env:RESOLVENEXA_MODEL_PROVIDER="groq"
$env:GROQ_API_KEY="gsk_your_free_key"
$env:GROQ_MODEL="openai/gpt-oss-120b"
$env:RESOLVENEXA_MODE="live"
streamlit run streamlit_app.py
```

3. Run the late-fee sample in the workspace. Both agent panels stream provider-backed output, the sidebar shows a "Live Mode — real agent inference via Groq free tier" badge with the remaining daily budget, and approval/dashboard behave as in local Live Mode.
4. To rehearse the safety path, also set `$env:RESOLVENEXA_DAILY_REQUEST_BUDGET="1"`, rerun a sample, and confirm the labelled "Continue in Demonstration Mode" notice appears.
5. Gemini as the secondary provider works the same way with `RESOLVENEXA_MODEL_PROVIDER=gemini` and `GEMINI_API_KEY`/`GEMINI_MODEL`.

## 11. Troubleshooting

| Symptom | Fix |
|---|---|
| `ModuleNotFoundError: No module named 'ollama'` or the factory raises "Ollama model provider is not installed" | Run `python -m pip install -e .` inside the activated venv (the install pulls `strands-agents[ollama]`). |
| `Connection refused http://127.0.0.1:11434` | Ollama is not running. Start it: `ollama serve` (or relaunch the Ollama app), then re-check with `curl http://127.0.0.1:11434/api/tags`. |
| `model "qwen2.5:3b-instruct" not found` | Pull it first: `ollama pull qwen2.5:3b-instruct`, or set `OLLAMA_MODEL` to a tag you already have (`ollama list`). |
| Responses are extremely slow | Expected on CPU. Use `qwen2.5:3b-instruct`, close heavy apps, or switch to Demonstration Mode for scripted demos. Keep the model loaded via the built-in `keep_alive="15m"`. |
| Supervisor classifies but no Complaints Agent result appears | The small model skipped the tool call; the built-in fallback invokes the complaints tool directly, so the result should still render. If it does not, rerun — CPU timing can truncate long generations. |
| Malformed JSON / missing fields in results | The parsers sanitize to defaults (severity `medium`, category `general_complaint`). Try the 7B model for tidier JSON if speed permits. |
| Dashboard is empty | It only shows interactions processed after the store existed. Run one sample in the workspace, approve it, then reopen the Dashboard page. |
| `resolvenexa.db` grew unexpectedly | It is local and git-ignored; delete the file any time to reset history. |
| Port 8501 already in use | `streamlit run streamlit_app.py --server.port 8502`. |
| `strands` import errors after upgrading | Recreate the venv and reinstall; keep Python 3.10–3.12. |
| Groq path raises "Provider 'groq' requires a free API key" | `GROQ_API_KEY` is not set locally or is not in Streamlit Secrets when hosted. The app refuses to guess; set the key or use Demonstration Mode. |
| Hosted run stops with the budget notice | Expected: the daily free-tier guard or Groq's own 429 was hit. The notice offers labelled Demonstration Mode; live analysis resumes next UTC day. |
