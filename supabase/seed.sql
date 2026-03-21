-- Seed file: run AFTER migrations
-- Creates profiles for the two users (auth.users must exist first via Supabase dashboard/CLI)

-- To create auth users use Supabase CLI or Dashboard:
-- Max (admin): max@hypnotiic.com
-- Kathya: kathya@hypnotiic.com

-- Then run this to set their profiles:
-- Replace the UUIDs with the actual IDs from auth.users

-- Example (replace with real UUIDs after creating auth users):
/*
INSERT INTO profiles (id, email, full_name, role, board_owner)
VALUES
  ('00000000-0000-0000-0000-000000000001', 'max@hypnotiic.com', 'Max', 'admin', 'max'),
  ('00000000-0000-0000-0000-000000000002', 'kathya@hypnotiic.com', 'Kathya', 'user', 'kathya');
*/

-- Sample prospect data for testing
/*
INSERT INTO prospects (board_owner, status, position, name, business_name, niche, email, instagram_handle, follower_count, avg_engagement_rate)
VALUES
  ('max', 'identified', 0, 'John Smith', 'JSmith Coaching', 'Business Coaching', 'john@example.com', 'jsmith_coach', 45000, 2.3),
  ('max', 'audited', 0, 'Mike Johnson', 'MJ Consulting', 'Life Coaching', 'mike@example.com', 'mikej_life', 120000, 1.8),
  ('max', 'contacted', 0, 'David Lee', 'DL Success', 'Mindset Coach', 'david@example.com', 'davidlee_mindset', 80000, 3.1),
  ('kathya', 'identified', 0, 'Sarah Williams', 'SW Wellness', 'Wellness Coach', 'sarah@example.com', 'sarah_wellness', 55000, 2.7),
  ('kathya', 'audited', 0, 'Emma Davis', 'ED Growth', 'Business Coach', 'emma@example.com', 'emma_grows', 95000, 2.1),
  ('kathya', 'replied', 0, 'Lisa Brown', 'LB Transform', 'Transformation Coach', 'lisa@example.com', 'lisa_transform', 67000, 3.5);
*/
