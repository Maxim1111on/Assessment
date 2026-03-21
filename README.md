# Hypnotiic Outbound System

A full-stack Kanban CRM + automated outreach engine for coaches and consultants.

## Architecture

```
frontend/    React + Tailwind + @hello-pangea/dnd  →  Vercel
backend/     Python + FastAPI + APScheduler        →  Railway
supabase/    PostgreSQL + Realtime + Auth          →  Supabase Cloud
```

## Features

### Kanban CRM
- Two boards: **Max** (men, coaches/consultants) and **Kathya** (women)
- 5 columns: Identified → Audited → Contacted → Replied → Booked
- Drag-and-drop with optimistic UI updates
- Real-time card movement via Supabase subscriptions
- Click any card to open a slide-out detail panel with audit, outreach history, and reply threads

### Automation Engine (5 phases)
1. **Discovery** — Nightly Apify scrape for ICP-matching Instagram/LinkedIn prospects
2. **Audit** — Claude Sonnet analyses last 12 posts: hook quality, engagement pattern, top weakness, one-line insight
3. **Outreach** — Claude writes email + Instagram DM + LinkedIn copy; email auto-sends via SendGrid
4. **Reply Detection** — SendGrid + Meta webhooks detect replies, Claude classifies sentiment (warm/hot/not interested), auto follow-up with Calendly link
5. **Booking** — Calendly webhook moves card to Booked, Twilio WhatsApp notifies Max + Kathya

---

## Setup

### 1. Supabase

1. Create a new Supabase project
2. Run migrations in the SQL editor in order:
   - `supabase/migrations/001_init.sql`
   - `supabase/migrations/002_rls.sql`
3. Create two auth users in Supabase dashboard (Authentication → Users):
   - `max@yourdomain.com` — admin, sees both boards
   - `kathya@yourdomain.com` — user, sees her board only
4. Run `supabase/seed.sql` with the actual user UUIDs from the auth.users table

### 2. Environment Variables

Copy `.env.example` to `.env` and fill in all API keys:

```bash
cp .env.example .env
```

| Key | Where to get it |
|-----|----------------|
| `SUPABASE_URL` + keys | Supabase → Settings → API |
| `ANTHROPIC_API_KEY` | console.anthropic.com |
| `SENDGRID_API_KEY` | app.sendgrid.com → Settings → API Keys |
| `APIFY_API_KEY` | console.apify.com → Settings → Integrations |
| `TWILIO_*` | twilio.com/console |
| `META_*` | developers.facebook.com → Your App |
| `PHANTOMBUSTER_API_KEY` | phantombuster.com → API |
| `CALENDLY_WEBHOOK_SIGNING_KEY` | calendly.com/integrations/webhooks |

### 3. Local Development

**Backend:**
```bash
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

**Frontend:**
```bash
cd frontend
npm install
cp .env.example .env  # fill in Supabase URL + anon key
npm run dev
```

**Docker (both):**
```bash
cp .env.example .env
docker-compose up
```

---

## Deployment

### Backend → Railway
1. Connect GitHub repo → set root dir to `/backend`
2. Add all env vars in Railway dashboard
3. Railway auto-detects the Dockerfile → deploys on push

### Frontend → Vercel
1. Connect GitHub repo → set root dir to `/frontend`
2. Add env vars: `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`, `VITE_API_BASE_URL` (Railway URL)
3. Vercel auto-detects Vite

### Webhook URLs (set after deploying backend)

| Service | Webhook URL |
|---------|------------|
| SendGrid Inbound Parse | `https://your-backend.up.railway.app/api/webhooks/sendgrid` |
| Meta/Instagram | `https://your-backend.up.railway.app/api/webhooks/meta` |
| Calendly | `https://your-backend.up.railway.app/api/webhooks/calendly` |
| Phantombuster | `https://your-backend.up.railway.app/api/webhooks/phantombuster` |

---

## Automation Schedule

| Job | Runs | Processes |
|-----|------|-----------|
| Discovery | Daily 2am | Scrapes Apify → creates `identified` cards |
| Audit | Hourly :30 | All `identified` cards → Claude audit → moves to `audited` |
| Outreach | Hourly :00 | All `audited` cards → Claude copy → sends → moves to `contacted` |
| Reply Detection | Webhook | Email/DM reply → sentiment → follow-up → moves to `replied` |
| Booking | Webhook | Calendly booking → moves to `booked` → WhatsApp alert |

Manual job trigger: `POST /api/admin/jobs/trigger/{job_id}`
Job IDs: `discovery_job`, `audit_job`, `outreach_job`