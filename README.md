# Personal AI Employee — Gold Tier

> *Your life and business on autopilot. Local-first, agent-driven, human-in-the-loop.*

**Hackathon:** Personal AI Employee Hackathon 0: Building Autonomous FTEs in 2026
**Tier:**  Gold — Autonomous Employee
**Tech Stack:** Claude Code + Obsidian + Python + Playwright (LinkedIn/WhatsApp) + Facebook/Instagram Graph API + Twitter API v2 (tweepy) + MCP + Odoo

---

## What It Does

This is a fully autonomous AI Employee that:
- **Watches** Gmail, WhatsApp, LinkedIn, and your filesystem 24/7
- **Thinks** using Claude Code as the reasoning engine
- **Plans** every action before executing (creates Plan.md files)
- **Acts** via MCP servers (email, WhatsApp, LinkedIn, Facebook, Instagram, Twitter, Odoo)
- **Asks** before sensitive actions (Human-in-the-Loop approval system)
- **Loops** autonomously using the Ralph Wiggum Stop Hook until all tasks are done
- **Reports** every Sunday with a CEO Accounting Briefing from Odoo

---

## Architecture

```
┌─────────────────────────────────────────────────────┐
│               EXTERNAL SOURCES                      │
│  Gmail │ WhatsApp │ LinkedIn │ Files │ Drop Folder  │
└──────────────────────┬──────────────────────────────┘
                       │ Watchers (Python)
                       ▼
                   /Inbox
              (unprocessed dump)
                       │
                       │  /process-inbox skill
                       ▼
                   /Plans
              (Claude creates plan)
                       │
                       ▼
               /Needs_Action
             (queued for execution)
                       │
          ┌────────────┴────────────┐
          │                         │
    Normal Action?          Sensitive Action?
          │                         │
          │                         ▼
          │              /Approvals/Pending
          │               (human reviews)
          │                         │
          │              ┌──────────┴──────────┐
          │         Approved              Rejected
          │              │                     │
          │    /Approvals/Approved    /Approvals/Rejected
          │              │
          └──────────────┘
                   │
                   ▼
               /Done (audit trail)

        ↑ Ralph Wiggum Loop (Stop Hook) ↑
        Keeps Claude working until /Done
```

### Components

| Layer | Component | Purpose |
|-------|-----------|---------|
| Brain | Claude Code | Reasoning, planning, execution |
| Memory/GUI | Obsidian Vault | Local markdown dashboard |
| Senses | Watchers (Python) | Gmail, WhatsApp, LinkedIn, FileSystem |
| Hands | MCP Servers | Email, WhatsApp, LinkedIn, Facebook, Instagram, Twitter, Odoo |
| Loop | Ralph Wiggum Hook | Autonomous multi-step task completion |
| Orchestrator | orchestrator.py | Master process + scheduling |

---

## Gold Tier Features

### 1. Odoo Accounting Integration (MCP)
- Self-hosted Odoo 19 Community via JSON-RPC API
- `/odoo-audit` skill: Weekly CEO Briefing with revenue, overdue invoices, collection rate
- `/odoo-invoice` skill: Create & confirm invoices with HITL approval
- Real-time financial data: customers, invoices, payments, overdue alerts

### 2. Social Media — Full Cross-Domain
| Platform | Post | Summary | HITL | MCP Server |
|----------|------|---------|------|-----------|
| LinkedIn | ✅ | ✅ | ✅ | `linkedin_mcp.py` |
| Facebook | ✅ | ✅ | ✅ | `facebook_mcp.py` |
| Instagram | ✅ | ✅ | ✅ | `instagram_mcp.py` |
| Twitter/X | ✅ | ✅ | ✅ | `twitter_mcp.py` |

### 3. Ralph Wiggum Loop (Stop Hook)
File: `.claude/hooks/ralph_wiggum.py`

When Claude tries to stop, the hook:
1. Checks `/Inbox` and `/Needs_Action` for pending items
2. If items remain → **exit code 2** → re-injects prompt → Claude loops
3. If all clear → **exit code 0** → Claude stops

```python
# Autonomous until done
if total_pending > 0:
    sys.stdout.write(build_prompt(pending, iteration))
    sys.exit(2)  # Block exit, keep working
else:
    sys.exit(0)  # All clear, stop
```

### 4. Human-in-the-Loop (HITL)
Every sensitive action creates an approval file:
```
/Approvals/Pending/ACTION_TYPE_timestamp.md
```
Human moves to `/Approved` → Approval Watcher executes → moves to `/Done`

### 5. Multiple MCP Servers
7 custom MCP servers, all with HITL:
- `email_mcp.py` — Gmail send/draft/search (Gmail API)
- `linkedin_mcp.py` — LinkedIn post/update/delete (Playwright)
- `whatsapp_mcp.py` — WhatsApp send (Playwright)
- `facebook_mcp.py` — Facebook post/summary (Graph API v25.0)
- `instagram_mcp.py` — Instagram post/summary (Graph API)
- `twitter_mcp.py` — Twitter/X tweet/summary (Twitter API v2 via tweepy)
- `odoo_mcp.py` — Odoo accounting (invoices, payments, reports) (JSON-RPC)

### 6. CEO Briefing (Monday Morning Report)
Scheduled every Sunday 9 PM via orchestrator:
- Revenue this week vs last 30 days
- Overdue invoices with days overdue
- Collection rate (alert if < 80%)
- Actionable recommendations

### 7. Comprehensive Audit Logging
Every action logged to `/Logs/YYYY-MM-DD.md`:
```
- [11:40:00] **odoo_audit**: CEO Briefing generated
- [11:40:00] **ralph_wiggum** loop #1: 3 pending items
- [22:33:56] **linkedin_post_success**: Post published
```

---

## Setup Instructions

### Prerequisites
- Python 3.13+
- Node.js v24+ LTS
- Claude Code (active subscription)
- Obsidian v1.10.6+
- Odoo 19 Community (self-hosted)

### Installation

```bash
# 1. Clone the repo
git clone <your-repo-url>
cd golden_tier

# 2. Install Python dependencies
uv install

# 3. Install Playwright browsers
uv run playwright install chromium

# 4. Set up social media sessions (one-time)
uv run python scripts/linkedin_setup.py    # LinkedIn
uv run python scripts/whatsapp_setup.py   # WhatsApp
uv run python scripts/facebook_setup.py   # Facebook + Instagram
# Twitter/X uses Official API v2 (not Playwright):
# 1. Go to developer.twitter.com → Create Free App
# 2. Enable "Read and Write" permissions
# 3. Add 5 API credentials to .mcp.json under twitter → env
# 4. Test: uv run python scripts/twitter_setup.py

# 5. Configure Odoo credentials in .mcp.json
# Edit ODOO_URL, ODOO_DB, ODOO_USER, ODOO_PASSWORD

# 6. Configure Gmail OAuth
# Download credentials.json from Google Cloud Console

# 7. Start everything
scripts/start_orchestrator.bat
```

### Auto-Start on Boot (Windows)
See `scripts/setup_task_scheduler.md` for Windows Task Scheduler setup.

---

## Agent Skills (Slash Commands)

| Command | Description |
|---------|-------------|
| `/process-inbox` | Triage /Inbox → create plans → move to /Needs_Action |
| `/update-dashboard` | Refresh Dashboard.md |
| `/move-to-done` | Mark completed items as done |
| `/create-approval` | Create HITL approval request |
| `/check-approvals` | Check and process approvals |
| `/daily-briefing` | Generate morning briefing |
| `/linkedin-post` | Generate + approve LinkedIn post |
| `/facebook-post` | Generate + approve Facebook/Instagram post |
| `/twitter-post` | Generate + approve tweet |
| `/odoo-audit` | Weekly accounting audit + CEO briefing |
| `/odoo-invoice` | Create invoice in Odoo with approval |
| `/ralph-wiggum` | Activate autonomous loop until all tasks done |

---

## Security

- **Credentials**: Never stored in vault. Use `.env` (gitignored) or MCP env vars.
- **Sessions**: Playwright cookies in `.facebook_cookies.json`, `.twitter_cookies.json` (gitignored)
- **HITL**: All external actions (email, social, payments) require human approval
- **Payments**: Any amount requires approval — no auto-pay ever
- **Audit Trail**: Every action logged permanently in `/Logs/`

### .gitignore (sensitive files excluded)
```
.env
credentials.json
token.json
*.cookies.json
*_session/
```

---

## Folder Structure

```
golden_tier/
├── .claude/
│   ├── hooks/
│   │   └── ralph_wiggum.py      # Stop hook (autonomous loop)
│   ├── skills/                   # All agent skills (slash commands)
│   │   ├── process-inbox/
│   │   ├── odoo-audit/
│   │   ├── facebook-post/
│   │   ├── twitter-post/
│   │   └── ralph-wiggum/
│   └── settings.json            # Hook registration
├── mcp-servers/
│   ├── email_mcp.py
│   ├── linkedin_mcp.py
│   ├── whatsapp_mcp.py
│   ├── facebook_mcp.py          # Gold tier
│   ├── twitter_mcp.py           # Gold tier
│   └── odoo_mcp.py              # Gold tier
├── watchers/
│   ├── gmail_watcher.py
│   ├── whatsapp_watcher.py
│   ├── linkedin_watcher.py
│   ├── filesystem_watcher.py
│   └── approval_watcher.py
├── scripts/
│   ├── facebook_setup.py        # Gold tier
│   ├── twitter_setup.py         # Gold tier
│   └── start_orchestrator.bat
├── orchestrator.py              # Master process
├── Dashboard.md                 # Real-time status
├── Company_Handbook.md          # Rules of engagement
└── .mcp.json                    # MCP server config
```

---

## Lessons Learned

1. **Twitter API v2 > Playwright for Twitter** — Official API (tweepy) is safer, no account ban risk. Free tier gives 1,500 tweets/month which is more than enough. Other platforms (LinkedIn, WhatsApp, Facebook, Instagram) use Playwright since they have no free public API.
2. **File-based HITL is elegant** — Moving files is intuitive; no UI needed
3. **Ralph Wiggum pattern solves "lazy agent"** — Stop hook keeps Claude working without user prompts
4. **Odoo JSON-RPC is powerful** — Full accounting system accessible with 5 lines of Python
5. **Obsidian as dashboard** — Local markdown is readable by humans AND Claude — perfect dual use
6. **MCP standardizes everything** — Same pattern for all 6 integrations, easy to add more

---

## Submission

- **Tier:** Gold — Autonomous Employee
- **Key Demo:** `/odoo-audit` → live CEO briefing from Odoo data
- **Key Demo:** Ralph Wiggum loop → autonomous inbox clearing
- **Security:** All credentials via env vars, HITL on all external actions

*Built with Claude Code + Anthropic MCP SDK*
