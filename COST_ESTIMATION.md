# COST_ESTIMATION.md — ResolveNexa AI running costs

## Local development and the Live Mode product (your laptop)

| Item | Cost |
|---|---|
| Python, Streamlit, Strands Agents SDK | Free (open source) |
| Ollama + `qwen2.5:3b-instruct` model | Free (open weights) |
| SQLite storage (`resolvenexa.db`) | Free (standard library) |
| AWS usage: Bedrock, AgentCore, CDK, IAM | **US$0** — not used; nothing is deployed or invoked |
| Electricity for local CPU inference | Pennies per session; not billable infrastructure |

Total recurring cost on localhost: **US$0**.

## Public demonstration

| Item | Cost | Notes |
|---|---|---|
| Domain `resolvenexa.com` | ~US$11–15 per year | Typical `.com` retail price; Cloudflare Registrar bills near wholesale (~US$10–11 + ICANN fee). Renewal price matters more than first-year promos — check the renewal rate before buying. |
| WHOIS privacy | US$0 | Included at Cloudflare, Namecheap, and most modern registrars |
| Streamlit Community Cloud hosting | US$0 | Live agent inference through Groq's free tier; usage guards keep the app inside the provider's free caps |
| Groq inference (hosted Live Mode) | US$0 | Free tier: roughly 10 requests/min, 100 requests/day, ~8K tokens/min, ~200K tokens/day for `gpt-oss-120b`-class models at the time of writing — re-check the console limits page before launch; no card on file, so no spend is possible |
| Landing page hosting (GitHub Pages / Cloudflare Pages) | US$0 | Static page with DNS as described in DEPLOYMENT_GUIDE.md |
| HTTPS certificates | US$0 | Automatic on both hosts |
| Optional: domain email (e.g., hello@resolvenexa.com) | US$0–30/year | Email forwarding (Cloudflare Email Routing) is free; a real mailbox (Google Workspace, Zoho paid tier) costs more |
| Optional: Gemini free tier as the secondary hosted provider | US$0 | Wired in the factory already; its free-tier daily caps are smaller than Groq's, so it is a backup, not the default |

Total recurring cost for the public demo: **the domain only, roughly US$11–15 per year.**

## Optional future upgrades (not part of the MVP)

| Upgrade | Typical cost |
|---|---|
| Alternative branding domain `.ai` | ~US$50–80 per year |
| Hosted LLM free tiers (instead of Demo Mode) | US$0 up to provider limits; usage caps apply |
| Paid Streamlit Teams (custom domain on the app itself) | ~US$20+/month per editor at list price |
| Managed hosting (Render/Railway etc.) if ever needed | From ~US$5–7/month |
| Real production deployment (incl. AWS path the codebase still supports) | Pay-as-you-go; deliberately avoided for this MVP |

## One-time setup costs

| Item | Cost |
|---|---|
| Repository analysis, local conversion, product shell, docs | US$0 (done in this workspace) |
| Landing page authoring (single static HTML) | US$0 if self-built |

## Summary

- Local product use and development: **US$0 recurring**.
- Public showcase with real hosted agent inference (Groq free tier): **US$0**, bounded by the app's own daily usage guards and the provider's free caps.
- Only spend: **one domain purchase per year (~US$11–15)** plus optional free-tier services.
- Every path in this MVP avoids paid cloud infrastructure by design; no card is on file with any inference provider, so no accidental spend is possible.
