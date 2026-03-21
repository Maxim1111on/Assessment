-- ─── Row Level Security ─────────────────────────────────────

-- Enable RLS on all tables
ALTER TABLE profiles ENABLE ROW LEVEL SECURITY;
ALTER TABLE prospects ENABLE ROW LEVEL SECURITY;
ALTER TABLE audits ENABLE ROW LEVEL SECURITY;
ALTER TABLE outreach_messages ENABLE ROW LEVEL SECURITY;
ALTER TABLE bookings ENABLE ROW LEVEL SECURITY;
ALTER TABLE webhook_events ENABLE ROW LEVEL SECURITY;

-- ─── Helper function to get current user's board_owner ──────
CREATE OR REPLACE FUNCTION get_user_board_owner()
RETURNS board_owner AS $$
  SELECT board_owner FROM profiles WHERE id = auth.uid();
$$ LANGUAGE sql SECURITY DEFINER;

CREATE OR REPLACE FUNCTION is_admin()
RETURNS BOOLEAN AS $$
  SELECT role = 'admin' FROM profiles WHERE id = auth.uid();
$$ LANGUAGE sql SECURITY DEFINER;

-- ─── Profiles policies ──────────────────────────────────────
CREATE POLICY "Users can view own profile"
  ON profiles FOR SELECT
  USING (id = auth.uid());

CREATE POLICY "Users can update own profile"
  ON profiles FOR UPDATE
  USING (id = auth.uid());

-- ─── Prospects policies ─────────────────────────────────────
-- Admin sees all, regular users see only their board
CREATE POLICY "View prospects by board"
  ON prospects FOR SELECT
  USING (
    is_admin() OR board_owner = get_user_board_owner()
  );

CREATE POLICY "Insert prospects by board"
  ON prospects FOR INSERT
  WITH CHECK (
    is_admin() OR board_owner = get_user_board_owner()
  );

CREATE POLICY "Update prospects by board"
  ON prospects FOR UPDATE
  USING (
    is_admin() OR board_owner = get_user_board_owner()
  );

CREATE POLICY "Delete prospects by board"
  ON prospects FOR DELETE
  USING (
    is_admin() OR board_owner = get_user_board_owner()
  );

-- ─── Audits policies ────────────────────────────────────────
CREATE POLICY "View audits via prospect board"
  ON audits FOR SELECT
  USING (
    EXISTS (
      SELECT 1 FROM prospects p
      WHERE p.id = audits.prospect_id
      AND (is_admin() OR p.board_owner = get_user_board_owner())
    )
  );

CREATE POLICY "Insert audits via prospect board"
  ON audits FOR INSERT
  WITH CHECK (
    EXISTS (
      SELECT 1 FROM prospects p
      WHERE p.id = prospect_id
      AND (is_admin() OR p.board_owner = get_user_board_owner())
    )
  );

-- ─── Outreach messages policies ─────────────────────────────
CREATE POLICY "View outreach via prospect board"
  ON outreach_messages FOR SELECT
  USING (
    EXISTS (
      SELECT 1 FROM prospects p
      WHERE p.id = outreach_messages.prospect_id
      AND (is_admin() OR p.board_owner = get_user_board_owner())
    )
  );

CREATE POLICY "Insert outreach via prospect board"
  ON outreach_messages FOR INSERT
  WITH CHECK (
    EXISTS (
      SELECT 1 FROM prospects p
      WHERE p.id = prospect_id
      AND (is_admin() OR p.board_owner = get_user_board_owner())
    )
  );

-- ─── Bookings policies ──────────────────────────────────────
CREATE POLICY "View bookings via prospect board"
  ON bookings FOR SELECT
  USING (
    EXISTS (
      SELECT 1 FROM prospects p
      WHERE p.id = bookings.prospect_id
      AND (is_admin() OR p.board_owner = get_user_board_owner())
    )
  );

-- ─── Webhook events — service role only ─────────────────────
-- Regular users cannot read webhook event logs
CREATE POLICY "Service role only for webhook events"
  ON webhook_events FOR ALL
  USING (auth.role() = 'service_role');
