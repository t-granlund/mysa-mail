# Mysa Mail

> Local-first AI email agent for Microsoft 365.  
> The model runs on your machine. Your email never leaves it.

[![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.110+-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![SvelteKit](https://img.shields.io/badge/SvelteKit-2.0-FF3E00?style=flat-square&logo=svelte&logoColor=white)](https://kit.svelte.dev)
[![Ollama](https://img.shields.io/badge/Ollama-local--first-111827?style=flat-square)](https://ollama.com)
[![WCAG](https://img.shields.io/badge/WCAG-2.2%20AA-2EA44F?style=flat-square)](https://www.w3.org/WAI/WCAG22/)
[![License](https://img.shields.io/badge/License-MIT-6366F1?style=flat-square)](LICENSE)

---

## What it is

Mysa Mail triages your Microsoft 365 inbox using five signal-based classifiers running entirely on your machine. It proposes actions — label, archive, delete, automate — and executes them only after you approve. No batch deletes. No surprise moves. The agent proposes; you dispose.

Cloud AI is an opt-in, not the default. Every inference call can run through a local [Ollama](https://ollama.com) model.

---

## Architecture

```
Microsoft 365 (Graph API)
          |
          v
    Email Ingestion
    (FastAPI + SQLite)
          |
    ------+------
    |    |    |    |    |
   [1]  [2]  [3]  [4]  [5]    <-- five classifiers run in parallel
    |    |    |    |    |
    +----+----+----+----+
          |
    Approval Queue            <-- every proposed action waits here
          |
    Human Review (SvelteKit)
          |
     approve? ---no---> discard
          |
         yes
          |
    Action Executor
          |
    Microsoft 365 (Graph API write)
```

```mermaid
flowchart TD
    MS365["Microsoft 365\nGraph API (read)"]
    DB[(SQLite\nemail_brain.db)]

    MS365 --> Ingest["Email Ingestion\n(FastAPI)"]
    Ingest --> DB

    subgraph Classifiers ["Five Classifiers (parallel)"]
        C1[Triage]
        C2[Receipts]
        C3[Sender Rules]
        C4[Automations]
        C5[Importance]
    end

    Ingest --> Classifiers
    LLM["Ollama\n(local LLM)"] -. inference .-> Classifiers

    Classifiers --> Queue["Approval Queue\n(proposed actions)"]
    Queue --> Review["SvelteKit UI\nHuman review"]

    Review -- approve --> Exec["Action Executor"]
    Review -- dismiss --> DB

    Exec --> MS365W["Microsoft 365\nGraph API (write)"]
```

---

## Classifiers

| # | Classifier | What it detects |
|---|-----------|-----------------|
| 1 | Triage | Urgency, routing, escalation candidates |
| 2 | Receipts | Purchase confirmations, 45+ merchant domains |
| 3 | Sender Rules | Relationship type, known senders, list hygiene |
| 4 | Automations | Rule candidates — emails worth automating away |
| 5 | Importance | High-signal from low-noise across all mailbox activity |

---

## Key design decisions

**Approval before every write.** The agent can read as aggressively as it wants; it cannot touch a single message until a human has reviewed and confirmed the proposed action. This is the pattern I now reach for in every agentic system I build.

**Local inference by default.** Ollama handles all LLM calls locally. Cloud models (OpenAI, Anthropic) are opt-in via config. The diff: your email content never leaves your machine unless you choose it.

**SQLite as the audit log.** Every classification, every proposed action, every approval and dismissal is written to `email_brain.db`. If anything behaves unexpectedly, the record is there.

**WCAG 2.2 AA throughout.** 44 px touch targets, full keyboard navigation, ARIA labels on every icon-only control, proper focus management in all modals.

---

## Stack

| Layer | Technology |
|-------|-----------|
| Backend | FastAPI (Python 3.11+) |
| Frontend | SvelteKit 2 |
| Storage | SQLite via aiosqlite |
| Inference | Ollama (local) / OpenAI / Anthropic (opt-in) |
| Identity | Microsoft Graph API (OAuth 2.0, device code flow) |
| Accessibility | WCAG 2.2 AA |

---

## Quick start

```bash
# 1. Clone and install Python deps
git clone https://github.com/t-granlund/mysa-mail.git
cd mysa-mail
uv venv && source .venv/bin/activate
uv pip install -e ".[dev]"

# 2. Set up your M365 app registration (Azure portal)
cp .env.example .env
# Edit .env with your CLIENT_ID and TENANT_ID

# 3. Install Ollama and pull a model
# https://ollama.com
ollama pull mistral

# 4. Run
uvicorn mysa_mail.main:app --reload
# UI: http://localhost:5173 (cd frontend && npm install && npm run dev)
```

---

## Project status

Active personal use. The approval-gate pattern and the classifier architecture are stable. The frontend is in continuous refinement.

---

## License

MIT. Use it, fork it, adapt the approval-gate pattern for your own agents.

---

*Built by [Tyler Granlund](https://tylergranlund.com) — IT operations engineer in Bella Vista, Arkansas.*
