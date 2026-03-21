-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- ─── Enums ──────────────────────────────────────────────────
CREATE TYPE prospect_status AS ENUM (
  'identified',
  'audited',
  'contacted',
  'replied',
  'booked',
  'archived'
);

CREATE TYPE board_owner AS ENUM ('max', 'kathya');

CREATE TYPE outreach_channel AS ENUM ('email', 'instagram_dm', 'linkedin');

CREATE TYPE outreach_status AS ENUM (
  'pending',
  'sent',
  'delivered',
  'opened',
  'replied',
  'bounced',
  'failed'
);

CREATE TYPE reply_sentiment AS ENUM ('warm', 'hot', 'not_interested', 'unclassified');

-- ─── Profiles ───────────────────────────────────────────────
-- Extends Supabase auth.users
CREATE TABLE profiles (
  id UUID PRIMARY KEY REFERENCES auth.users(id) ON DELETE CASCADE,
  email TEXT NOT NULL,
  full_name TEXT,
  role TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('admin', 'user')),
  board_owner board_owner,  -- NULL = admin (sees all)
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ─── Prospects ──────────────────────────────────────────────
CREATE TABLE prospects (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  board_owner board_owner NOT NULL,
  status prospect_status NOT NULL DEFAULT 'identified',
  position INTEGER NOT NULL DEFAULT 0,

  -- Identity
  name TEXT NOT NULL,
  business_name TEXT,
  niche TEXT,

  -- Contact
  email TEXT,
  instagram_handle TEXT,
  instagram_url TEXT,
  linkedin_url TEXT,
  website_url TEXT,

  -- Social metrics (populated by discovery job)
  follower_count INTEGER,
  following_count INTEGER,
  post_count INTEGER,
  avg_engagement_rate DECIMAL(5,2),
  posts_per_week DECIMAL(4,1),

  -- Meta
  source TEXT DEFAULT 'manual' CHECK (source IN ('apify', 'phantombuster', 'manual')),
  notes TEXT,
  calendly_event_id TEXT UNIQUE,

  -- Timestamps
  last_action_at TIMESTAMPTZ,
  contacted_at TIMESTAMPTZ,
  replied_at TIMESTAMPTZ,
  booked_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- Auto-update updated_at
CREATE OR REPLACE FUNCTION update_updated_at()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = NOW();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

CREATE TRIGGER prospects_updated_at
  BEFORE UPDATE ON prospects
  FOR EACH ROW EXECUTE FUNCTION update_updated_at();

-- ─── Audits ─────────────────────────────────────────────────
CREATE TABLE audits (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  prospect_id UUID NOT NULL REFERENCES prospects(id) ON DELETE CASCADE,

  -- Scores
  hook_quality_score INTEGER CHECK (hook_quality_score BETWEEN 0 AND 10),
  overall_score INTEGER CHECK (overall_score BETWEEN 0 AND 100),

  -- Analysis (Claude output)
  engagement_pattern TEXT,
  content_type_breakdown JSONB,
  top_weakness TEXT,
  one_line_insight TEXT,  -- Used as outreach hook
  full_audit_text TEXT,

  -- Raw data
  posts_analyzed INTEGER,
  raw_posts_data JSONB,

  audited_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ─── Outreach Messages ──────────────────────────────────────
CREATE TABLE outreach_messages (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  prospect_id UUID NOT NULL REFERENCES prospects(id) ON DELETE CASCADE,

  channel outreach_channel NOT NULL,
  status outreach_status NOT NULL DEFAULT 'pending',
  sequence_step INTEGER NOT NULL DEFAULT 1,

  subject TEXT,
  body TEXT NOT NULL,

  -- External IDs
  sendgrid_message_id TEXT,
  meta_message_id TEXT,
  phantombuster_message_id TEXT,

  -- Reply
  reply_text TEXT,
  reply_sentiment reply_sentiment,
  reply_received_at TIMESTAMPTZ,

  -- Timestamps
  sent_at TIMESTAMPTZ,
  opened_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ─── Bookings ───────────────────────────────────────────────
CREATE TABLE bookings (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  prospect_id UUID NOT NULL REFERENCES prospects(id) ON DELETE CASCADE,

  calendly_event_id TEXT NOT NULL UNIQUE,
  event_uri TEXT,
  event_name TEXT,
  scheduled_at TIMESTAMPTZ NOT NULL,
  invitee_email TEXT,
  invitee_name TEXT,

  whatsapp_notification_sent BOOLEAN DEFAULT FALSE,
  confirmation_email_sent BOOLEAN DEFAULT FALSE,

  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- ─── Webhook Events (idempotency log) ───────────────────────
CREATE TABLE webhook_events (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  source TEXT NOT NULL CHECK (source IN ('sendgrid', 'meta', 'phantombuster', 'calendly')),
  external_event_id TEXT,
  payload JSONB NOT NULL,
  processed BOOLEAN DEFAULT FALSE,
  processed_at TIMESTAMPTZ,
  error TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),

  UNIQUE(source, external_event_id)
);

-- ─── Indexes ────────────────────────────────────────────────
CREATE INDEX idx_prospects_board_owner ON prospects(board_owner);
CREATE INDEX idx_prospects_status ON prospects(status);
CREATE INDEX idx_prospects_board_status ON prospects(board_owner, status, position);
CREATE INDEX idx_prospects_created_at ON prospects(created_at DESC);
CREATE INDEX idx_audits_prospect_id ON audits(prospect_id);
CREATE INDEX idx_outreach_prospect_id ON outreach_messages(prospect_id);
CREATE INDEX idx_outreach_sendgrid_id ON outreach_messages(sendgrid_message_id);
CREATE INDEX idx_outreach_meta_id ON outreach_messages(meta_message_id);
CREATE INDEX idx_bookings_prospect_id ON bookings(prospect_id);
CREATE INDEX idx_webhook_events_source_external ON webhook_events(source, external_event_id);
