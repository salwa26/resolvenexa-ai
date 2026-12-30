# DEPLOYMENT_GUIDE.md — Publishing ResolveNexa AI for free

## 0. Reality check (read first)

- **Your laptop cannot be reached from the internet.** Streamlit Community Cloud runs its own Linux container and cannot call Ollama on your `localhost`. Never expose your machine to do this.
- **Streamlit Community Cloud containers are small** (roughly 1 GB RAM shared resources). They cannot run a useful local LLM.
- Therefore the hosted build runs **real agent inference through Groq's free tier**: the same Supervisor and Complaints Agents receive a Groq-backed model from the provider factory, so classification, tool calling, severity/routing analysis, the approval gate, and the dashboard all execute with live model calls — at zero cost and with no card on file.
- Groq's free tier is capped (about 10 requests/minute, 100 requests/day, and token caps per model at the time of writing). The built-in usage guards keep the app inside those caps, and the clearly-labelled Demonstration Mode remains available as an explicit user fallback when limits are hit.
- "OpenAI-compatible" refers only to the API format used by Groq's endpoint. No OpenAI account, subscription, or billing exists anywhere in this project. Nothing paid is ever provisioned or enabled automatically.

## 1. What gets published where

| Piece | Where | Cost |
|---|---|---|
| Streamlit app (Demo Mode) | Streamlit Community Cloud at `https://<your-app>.streamlit.app` | Free |
| Landing page for `resolvenexa.com` | GitHub Pages or Cloudflare Pages | Free |
| Domain `resolvenexa.com` | Registrar of your choice | ~US$11–15/year |

Streamlit custom domains are a paid Teams feature, so the free pattern is: the domain serves a landing page, and that page links (or redirects) visitors to the Streamlit app URL. Both are reachable from one brand experience.

## 2. Prepare the repository

1. Create a public GitHub repository (for example `resolvenexa-ai`) and push this folder.
2. Before pushing, confirm hygiene:
   - `.env` is NOT committed (already in `.gitignore`).
   - No `*.db` files are committed (already in `.gitignore`).
   - No keys, tokens, or credentials exist in any file.
3. Keep in the repo: `streamlit_app.py`, `pages/`, `src/`, `shared/`, `config/`, `sample_transcripts/`, `scripts/`, `pyproject.toml`, docs, `LICENSE`, `NOTICE`.

## 3. Deploy to Streamlit Community Cloud

1. Sign in at https://share.streamlit.io with your GitHub account.
2. Click **New app**, pick the repository and branch, and set:
   - **Main file path:** `streamlit_app.py`
   - **Python version:** 3.12 (or 3.11)
3. Open **Settings → Secrets** for the app and add:

```toml
# Free hosted inference (Groq free tier — no card, no billing)
GROQ_API_KEY = "gsk_your_free_groq_key"
RESOLVENEXA_MODEL_PROVIDER = "groq"
GROQ_MODEL = "openai/gpt-oss-120b"

# Keep live hosted inference as the hosted run mode
RESOLVENEXA_MODE = "live"

# Optional guard tuning (defaults already sit below Groq's free-tier limits:
# 10 RPM, 100 requests/day, 8K TPM, 200K TPD for gpt-oss-120b)
RESOLVENEXA_MAX_TOKENS = "700"
RESOLVENEXA_DAILY_REQUEST_BUDGET = "90"
RESOLVENEXA_DAILY_TOKEN_BUDGET = "180000"
RESOLVENEXA_SESSION_RUN_BUDGET = "10"
```

   Secrets are encrypted and never appear in your repository. The startup secrets bridge copies them into the environment before any agent is constructed. Use this mechanism for any future key as well — never hard-code keys, never commit `.env`.
                                      fvc
4. Deploy, then verify the hosted live path:
   - Create a free key at console.groq.com (no credit card) and confirm your organization's current limits on the console's limits page.
   - Run one complaint sample in **Live Demo**. Both agent panels must stream provider-backed output (not the Demonstration Mode badge), the supervisor reasoning must appear, the Complaints Agent must return severity/category/routing, and the approval gate must update the dashboard.
   - Check the sidebar budget badge decrements by the per-run estimate.
   - Sanity-test the safety path once: temporarily set `RESOLVENEXA_DAILY_REQUEST_BUDGET = "1"` in Secrets, reboot the app, run a sample, and confirm the labelled "Continue in Demonstration Mode" notice appears. Then restore the value.
5. Community Cloud apps sleep when idle; the first request after idleness takes a minute to wake. That is normal.

## 4. Hosted inference details and fallbacks

The hosted build uses Groq's free tier through Strands' OpenAI-compatible provider, selected by the same `create_model()` factory used for local Ollama — the agents themselves are unchanged. If Groq ever tightens its free limits, switch the hosted Secrets to the secondary provider:

```toml
RESOLVENEXA_MODEL_PROVIDER = "gemini"
GEMINI_API_KEY = "your_free_key"
GEMINI_MODEL = "gemini-2.5-flash"
```

Both providers are wired today; no code change is needed to switch. When a provider rate-limits (HTTP 429) or the app's own daily guard is spent, the workspace explains the situation and offers the clearly-labelled **Continue in Demonstration Mode** button — an explicit user choice, never an automatic fallback, and never a switch to any paid API (none are configured anywhere in the project).

## 5. Purchase and connect `resolvenexa.com`

1. Buy `resolvenexa.com` at any registrar (Cloudflare Registrar sells at wholesale cost; Namecheap/GoDaddy are fine too). Enable WHOIS privacy — usually free.
2. Build the landing page (a single static HTML page is enough): product name, one-paragraph problem/solution, a screenshot, and a prominent **Try the live demo** button linking to your `https://<your-app>.streamlit.app` URL.
3. Host it for free:
   - **GitHub Pages:** create a repo with an `index.html`, enable Pages in settings.
   - **Cloudflare Pages:** connect the repo or upload the file; add the site in your Cloudflare account.
4. Point DNS at the host:
   - GitHub Pages: at your registrar, create `A` records for the apex `resolvenexa.com` pointing to GitHub's published apex IPs (shown in GitHub's custom-domain instructions) and a `CNAME` for `www`.
   - Cloudflare Pages: keep the domain's nameservers at Cloudflare and add the apex as a custom domain in Pages; DNS is configured for you.
5. Optional nicety: a redirect rule so `app.resolvenexa.com` forwards to the Streamlit app URL (Cloudflare Redirect Rules do this on the free plan). Custom-domain serving on Streamlit itself requires their paid Teams plan.
6. Enable HTTPS (automatic on both hosts) and verify the landing page loads over `https://resolvenexa.com` with a working demo link.

## 6. Security checklist

- [ ] No secrets in Git history (`git log -p | findstr /i "key token secret"` as a quick sanity scan).
- [ ] Streamlit Secrets hold all hosted configuration.
- [ ] Contact and privacy emails on the pages are addresses you control.
- [ ] `.env` and `*.db` remain git-ignored.
- [ ] Synthetic-data statement visible on Samples and Privacy pages.


---

## Live deployment record (updated 2026-12-30)

Verified state:

- Streamlit Community Cloud app is **public** and loads for signed-out visitors; badge shows Live Mode with real Groq inference (hosted sample verified end to end: classification, tool-routed complaints analysis with Billing & Fees routing after the normalization commit, human approval, `live-groq` dashboard rows).
- Canonical app URL currently assigned by Streamlit:
  `https://resolvenexa-ai-vnehzdarzhnnqld2kuwbnz.streamlit.app/`
  A shorter custom subdomain (for example `resolvenexa-demo`) may be set in App settings → App URL after deleting duplicate private app cards; if renamed, update the two `href` values in `landing/index.html` accordingly.
- Landing page source: `landing/index.html`; upload copy refreshed at `Desktop\resolvenexa-site\index.html`; both demo links point at the canonical app URL above.
- Repository `salwa26/resolvenexa-ai` is clean and pushed through commit `1c10e23` ("Point landing demo links at the assigned Streamlit app URL").
- Groq free-tier limits confirmed from the account console (gpt-oss-120b: 10 RPM, 100 RPD, 8K TPM, 200K TPD); app guards aligned at ~90 requests / 180K tokens / 3 requests + 6K tokens per run (~30 full analyses per UTC day).

Remaining owner actions (dashboard logins only):

1. Cloudflare Pages → Direct Upload of `Desktop\resolvenexa-site` (exactly 1 file) → deploy → verify the `resolvenexa.pages.dev` preview renders.
2. Same Pages project → Domains → attach `resolvenexa.com` and `www.resolvenexa.com` (creates the DNS records; the domain currently has none — external lookup returns NXDOMAIN until this step runs).
3. Optional clean public link: Cloudflare → Rules → Redirect Rules → `app.resolvenexa.com` → canonical app URL (301).
4. Cloudflare → domain → Email → Email Routing: verify personal inbox, create `hello@resolvenexa.com` forward; after it forwards, update the app Contact/Privacy placeholder emails and push that commit.
5. AWS account created with `hello@resolvenexa.com`; record the 12-digit Account ID; set a $1 billing alarm.
6. Submit the startup credits form at `https://aws.amazon.com/startups/credits/kiro` (Starter tier; website `https://resolvenexa.com`; same email; bootstrapped; no Activate credits) before the December 31, 2026 window closes. Credits arrive by email on rolling review, deposit to the AWS Account ID, and last one year — cancel the subscription in AWS Billing before they expire to avoid automatic paid continuation.
