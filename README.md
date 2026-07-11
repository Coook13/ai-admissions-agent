# AI Admissions Agent

A reusable AI growth system for education SMEs: Facebook ad creative generation plus a
LINE chatbot that qualifies admissions leads with Claude, logs them to a Google Sheet, and
hands hot prospects to human staff.

Built around a simple idea — a small school does not need a marketing team, a designer, and a
front-desk person to run a paid-acquisition funnel. It needs a paid ad, a fast and patient
first responder, and a clean handoff the moment a parent is ready to visit. This system is the
software layer that does the first two and triggers the third.

## What it does

The system is two cooperating apps that share one config, one Claude client, and one Google
service account.

1. **LINE admissions chatbot** (`app/`, deployed) — the always-on front door. A Facebook ad
   drives a parent to add the school's LINE Official Account. From that point every message is
   answered by Claude in Thai, in the school's voice: it answers questions about tuition,
   curriculum, and visits, and quietly works toward one goal — booking a campus visit. When a
   parent commits, the bot writes the lead to a Google Sheet and pushes a notification to staff
   so a human takes over at exactly the right moment.

2. **Creative loop** (`scripts/creative_loop/`, local operator tool) — an ad-copy studio. The
   marketer describes an event and an aesthetic; Claude writes six Thai ad variations across
   distinct angles; each is rendered to a finished 1080×1350 image. The operator picks favorites,
   the system regenerates around the winners, and the best three are exported ready to upload.

## Architecture

```mermaid
flowchart TD
    A[Facebook / Instagram ad] -->|Add friend or message| B[LINE Official Account]
    B -->|Webhook event| C[FastAPI /webhook]
    C -->|Verify X-Line-Signature| D{Event type}
    D -->|follow| E[Log NEW lead + welcome push]
    D -->|message| F[Claude qualification]
    F -->|reply / status / extracted| G[LINE reply to parent]
    F --> H[(Google Sheet CRM)]
    F -->|status = booked| I[Push handoff to staff LINE]
    E --> H

    subgraph Offline[Creative loop — local operator tool]
        J[Operator brief] --> K[Claude: 6 ad variations]
        K --> L[Jinja2 + Playwright render PNG]
        L --> M[Pick winners]
        M -->|4 close + 2 wildcard| K
        M --> N[Export final 3 ads]
    end
    N -.upload.-> A
```

**Qualification contract.** Claude is asked to return strict JSON — `reply` (what the parent
sees), `status` (`active` / `booked` / `cold`), and `extracted` (child's grade, preferred visit
day). `status` drives the side effects: `booked` updates the sheet to HOT and pushes staff;
`cold` marks the lead and stays quiet. If the model ever returns non-JSON, the client degrades
gracefully and treats the raw text as the reply, so a parent never sees an error.

**State.** Conversation history is deliberately in-memory and per-user — cheap, and fine for a
free-tier host where cold starts are expected. Anything that must survive a restart (the lead
itself) is written to Google Sheets, which doubles as a zero-cost CRM the school can read in a
browser.

**Rendering.** The ad renderer fills a Jinja2 HTML template and screenshots it with headless
Chromium (Playwright) at 2× device scale. HTML/CSS as a design surface means new layouts are
just new templates, and the same template drives a self-contained, no-install editable file the
school can hand to a non-technical staffer.

## Stack

- **FastAPI** + **Uvicorn** — webhook server and the local creative-loop server
- **Anthropic Claude** (`claude-haiku-4-5`) — lead qualification and ad-copy generation
- **LINE Messaging API** — reply / push / profile, with HMAC-SHA256 webhook signature verification
- **Google Sheets** via `gspread` + service-account auth — lead CRM
- **Jinja2 + Playwright (Chromium)** — HTML-to-PNG ad rendering
- **Google Drive** (optional) + **Canva Connect API** (optional, tier-gated fallback path)
- **pytest** + `pytest-asyncio` — the suite mocks every external call, so it runs offline

## Repo layout

```
app/                     LINE admissions bot (deployed)
  main.py                Webhook: signature verify + event fan-out
  handlers.py            follow / message handlers, staff handoff
  claude_client.py       Claude calls: qualification + ad-copy batch
  conversation.py        In-memory per-user history
  line_client.py         LINE reply / push / profile + signature check
  sheets_client.py       Google Sheets lead CRM
  render_html.py         AdSpec -> HTML -> PNG (Playwright)
  templates_html/        Ad layout templates
scripts/creative_loop/   Local ad-generation studio
  server.py              generate / iterate / finalize endpoints
  state.py               In-memory session store
  templates_registry.py  Canva template slot metadata
  canva.py, drive.py     Optional Canva + Drive integrations
  build_editable.py      Emit a standalone editable ad HTML file
tests/                   Fully-mocked unit tests
```

## Running it

```bash
python -m venv venv
venv/Scripts/activate            # Windows; use source venv/bin/activate on macOS/Linux
pip install -r requirements.txt
venv/Scripts/playwright install chromium
cp .env.example .env             # then fill in credentials

# LINE bot
uvicorn app.main:app --reload

# Creative loop UI (opens http://localhost:8001)
python -m scripts.creative_loop.server

# Tests (no credentials or network needed)
pytest -v
```

Deployment target is any container/PaaS host; `render.yaml` shows a minimal Render web-service
config that runs only the LINE bot. Point the LINE webhook at `https://<host>/webhook`.

## Case study: an AI-run admissions funnel for a Bangkok private school

*Details generalized; this describes the engagement pattern, not a specific client.*

The system was built for a small bilingual (Thai–English) private school in Bangkok serving
kindergarten through grade 6 — the kind of school that competes for enrollment on warmth and
individual attention, not brand budget. Admissions ran the way it does at most schools that
size: a phone number, a Facebook page, and a front office that could only answer inquiries
during working hours. Ad spend leaked because interest arrived at night and on weekends, when
no one was there to catch it.

The engagement automated the top of the funnel end to end:

- **First response, always.** Every parent who reaches the school's LINE account gets an
  immediate, on-brand reply and a real conversation — not an auto-responder. Claude handles the
  long tail of questions (tuition, curriculum, class sizes, the visit process) and steers toward
  booking a campus tour.
- **Qualification instead of a form.** Rather than making parents fill in a form, the bot infers
  what matters — the child's grade level and a workable visit day — from natural conversation,
  and only escalates to a human when a parent is actually ready to book.
- **A CRM the school already knew how to use.** Every lead lands in a Google Sheet with source,
  status, and extracted details. No new dashboard to learn; the office opens a spreadsheet.
- **Creative velocity without a designer.** For each campaign the marketing operator generated a
  batch of ad variations, iterated toward the strongest, and exported finished creative — copy
  and layout together — in one sitting. A separate self-contained editable file let a
  non-technical staff member re-caption an ad without touching the codebase.

**Qualitatively**, the funnel stopped losing after-hours interest, gave the front office a
prioritized queue instead of a cold inbox, and let one person run paid campaigns that previously
would have needed a small agency. The interesting engineering was in the seams: a strict-JSON
qualification contract that fails soft, a status field that cleanly separates "keep chatting"
from "get a human now," and treating HTML as the ad design surface so new creative is just a new
template.

The approach is deliberately generic. Nothing in the funnel is specific to one school — swap the
system prompt, the school profile, and the ad templates, and the same pipeline runs for any
education SME that markets on social and closes in conversation.
