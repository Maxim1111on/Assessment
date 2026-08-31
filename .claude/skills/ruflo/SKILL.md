---
name: ruflo
description: RuFlo V3 — full-stack Kanban CRM with 5-phase automated outreach engine. Use when building, extending, or debugging the prospect pipeline, Kanban board, AI-powered audits, outreach generation, or webhook integrations.
version: 3.0.0
category: application
tags:
  - crm
  - kanban
  - outreach
  - automation
  - claude
  - supabase
  - fastapi
  - react
author: Claude Flow
---

# RuFlo V3 — Kanban CRM & Outreach Automation

## Overview

RuFlo is a full-stack prospect outreach platform combining a React Kanban CRM with a Python/FastAPI backend, Supabase (PostgreSQL), and Claude AI. It automates 5 sequential phases from prospect discovery through booking.

## Architecture

```
frontend/          React + Vite + Tailwind + @hello-pangea/dnd
backend/           Python + FastAPI + APScheduler
  ├── phases/      One module per pipeline phase
  ├── webhooks/    SendGrid, Meta, Calendly, Phantombuster handlers
  └── jobs/        Scheduled background jobs
supabase/
  ├── migrations/  Schema + RLS policies
  └── seed.sql     Initial user profiles
```

## The 5-Phase Pipeline

### Phase 1 — Discovery (Nightly, Apify)
- Scrapes Instagram and LinkedIn for ICP-matching coaches/consultants
- Filters: gender, niche, follower count, engagement rate
- **Max board**: male coaches | **Kathya board**: female coaches
- Creates `prospects` rows with status `identified`

### Phase 2 — Audit (Every 2h, Claude Sonnet)
- Analyzes last 12 posts per prospect
- Outputs: hook quality score (0–100), engagement patterns, personalized insights
- Writes results to `audits` table; prospect moves to `audited`

### Phase 3 — Outreach (Every 4h, Claude + SendGrid)
- Claude generates 3 message variants: email, Instagram DM, LinkedIn
- Hooks reference specific content insights from the audit
- Email auto-sends via SendGrid; DM/LinkedIn copied manually
- Writes to `outreach_messages`; prospect moves to `contacted`

### Phase 4 — Reply Detection (Webhook, Claude)
- Processes SendGrid inbound + Meta webhook events
- Claude classifies sentiment: `warm` | `hot` | `not_interested`
- Auto-generates follow-up copy based on sentiment
- Prospect moves to `replied`

### Phase 5 — Booking (Calendly Webhook)
- Receives Calendly booking event
- Sets prospect status to `booked`
- Sends WhatsApp notification via Twilio

## Database Schema

### Tables
| Table | Key columns |
|---|---|
| `profiles` | id, email, role (admin/user), board_owner |
| `prospects` | id, board_owner, status (enum), instagram_handle, follower_count, engagement_rate |
| `audits` | id, prospect_id, hook_quality_score, raw_analysis |
| `outreach_messages` | id, prospect_id, channel (enum), content, status, sent_at |
| `bookings` | id, prospect_id, calendly_event_id, scheduled_at |
| `webhook_events` | id, source, payload, processed_at |

### Enums
```sql
prospect_status:    identified | audited | contacted | replied | booked
board_owner:        max | kathya
outreach_channel:   email | instagram_dm | linkedin
outreach_status:    draft | sent | delivered | failed
reply_sentiment:    warm | hot | not_interested
```

### RLS Policies
- Admins see all boards
- Users see only their assigned `board_owner` rows
- Background jobs use the service-role client to bypass RLS

## Key Integrations

| Service | Purpose | Env var |
|---|---|---|
| Supabase | Database + auth + realtime | `SUPABASE_URL`, `SUPABASE_ANON_KEY`, `SUPABASE_SERVICE_ROLE_KEY` |
| Anthropic | Content audits + outreach generation + sentiment | `ANTHROPIC_API_KEY` |
| SendGrid | Email send + inbound webhook | `SENDGRID_API_KEY`, `SENDGRID_WEBHOOK_SECRET` |
| Apify | Instagram/LinkedIn scraping | `APIFY_API_KEY` |
| Twilio | WhatsApp notifications | `TWILIO_ACCOUNT_SID`, `TWILIO_AUTH_TOKEN`, `TWILIO_WHATSAPP_FROM` |
| Calendly | Booking webhook | `CALENDLY_WEBHOOK_SECRET` |
| Meta | Instagram reply webhook | `META_VERIFY_TOKEN`, `META_APP_SECRET` |
| Phantombuster | LinkedIn scraping supplement | `PHANTOMBUSTER_API_KEY` |

## Frontend Structure

```
src/
  components/
    KanbanBoard.tsx      Drag-and-drop board (@hello-pangea/dnd)
    ProspectCard.tsx     Card per column
    ProspectDrawer.tsx   Side drawer with 3 tabs
      tabs/
        DetailTab.tsx    Prospect info + contact methods
        AuditTab.tsx     Hook score + engagement breakdown
        OutreachTab.tsx  Message history + send/copy buttons
    AddProspectModal.tsx Manual prospect creation
  hooks/
    useProspects.ts      Supabase realtime subscription
  lib/
    supabase.ts          Client init (anon + service role)
    api.ts               Backend API calls
```

## Backend Structure

```
app/
  main.py               FastAPI app + scheduler init
  auth.py               JWT validation + RBAC
  phases/
    discovery.py        Apify scraper + ICP filter
    audit.py            Claude content analysis
    outreach.py         Claude message generation + SendGrid send
    reply_detection.py  Webhook classifier + follow-up gen
    booking.py          Calendly handler + Twilio WhatsApp
  webhooks/
    sendgrid.py         Inbound email + signature verify
    meta.py             Instagram webhook + signature verify
    calendly.py         Booking event handler
    phantombuster.py    LinkedIn supplement
  models.py             SQLAlchemy / Pydantic models
  scheduler.py          APScheduler job definitions
  supabase_client.py    Anon + service-role clients
```

## Claude Prompt Patterns

### Audit Prompt (Phase 2)
```python
system = """You are a content audit specialist. Analyze the provided Instagram posts
and return a JSON object with: hook_quality_score (0-100), top_performing_formats,
engagement_patterns, content_gaps, and personalized_insight."""
```

### Outreach Prompt (Phase 3)
```python
system = """You are a personalized outreach specialist. Generate 3 message variants
(email, instagram_dm, linkedin) that reference specific content insights. Avoid
generic compliments. Reference actual post content. Keep DMs under 300 chars."""
```

### Sentiment Prompt (Phase 4)
```python
system = """Classify the reply sentiment as one of: warm, hot, not_interested.
Then generate an appropriate follow-up message. Return JSON: {sentiment, follow_up}."""
```

## ICP Filter Configuration

```python
ICP_CONFIG = {
    "max": {
        "gender": "male",
        "niches": ["business", "fitness", "mindset", "entrepreneur"],
        "follower_min": 10_000,
        "follower_max": 500_000,
        "engagement_min": 0.02,
    },
    "kathya": {
        "gender": "female",
        "niches": ["lifestyle", "wellness", "coaching", "personal_development"],
        "follower_min": 5_000,
        "follower_max": 300_000,
        "engagement_min": 0.025,
    },
}
```

## Development Workflow

### Local Setup
```bash
# Backend
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env  # fill in keys
uvicorn app.main:app --reload

# Frontend
cd frontend
npm install
cp .env.example .env.local  # fill in VITE_ keys
npm run dev

# Docker (both services)
docker-compose up
```

### Supabase Migrations
```bash
supabase db push          # apply migrations
supabase db seed          # run seed.sql
```

### Adding a New Webhook
1. Create handler in `backend/app/webhooks/<service>.py`
2. Verify signature at the boundary before processing
3. Write raw payload to `webhook_events` table first
4. Process idempotently (check for duplicate event IDs)
5. Register route in `app/main.py`

### Adding a New Pipeline Phase
1. Create `backend/app/phases/<name>.py`
2. Define the APScheduler job in `scheduler.py`
3. Add a new `prospect_status` enum value via Supabase migration
4. Update the Kanban column list in `KanbanBoard.tsx`
5. Update RLS policies if the new status requires access changes

## Common Patterns

### Optimistic UI (Kanban drag)
```typescript
// Update local state immediately, then sync to backend
const handleDragEnd = (result) => {
  if (!result.destination) return;
  setProspects(prev => reorder(prev, result.source, result.destination));
  api.updateProspectStatus(result.draggableId, result.destination.droppableId);
};
```

### Supabase Realtime Subscription
```typescript
useEffect(() => {
  const channel = supabase
    .channel('prospects')
    .on('postgres_changes', { event: '*', schema: 'public', table: 'prospects' }, handleChange)
    .subscribe();
  return () => supabase.removeChannel(channel);
}, []);
```

### Service Role for Background Jobs
```python
# Never expose service role key to frontend
supabase_admin = create_client(SUPABASE_URL, SUPABASE_SERVICE_ROLE_KEY)
```

## Security Rules

- Verify webhook signatures before processing (SendGrid HMAC, Meta HMAC, Calendly)
- Never expose `SUPABASE_SERVICE_ROLE_KEY` to the frontend
- JWT validation on every protected backend route
- Sanitize all Apify/scraper output before inserting into DB
- Rate-limit outreach sends to respect platform limits
