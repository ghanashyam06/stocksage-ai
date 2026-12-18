-- ============================================================
-- StockSage AI — Supabase Schema + RLS Policies
-- 
-- YOUR TABLES ARE ALREADY CREATED.
-- Run ONLY this section in Supabase → SQL Editor → New query
-- to enable Row Level Security and allow the app to read/write.
-- ============================================================

-- Enable RLS on all tables (safe to run again)
ALTER TABLE public.predictions      ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.watchlist         ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.training_history  ENABLE ROW LEVEL SECURITY;
ALTER TABLE public.backtest_results  ENABLE ROW LEVEL SECURITY;

-- Drop old policies if they exist, then recreate
DROP POLICY IF EXISTS "allow_all_predictions"  ON public.predictions;
DROP POLICY IF EXISTS "allow_all_watchlist"     ON public.watchlist;
DROP POLICY IF EXISTS "allow_all_training"      ON public.training_history;
DROP POLICY IF EXISTS "allow_all_backtest"      ON public.backtest_results;

-- Allow full access to anon and authenticated roles
-- (This is a project/demo app — no per-user auth required)
CREATE POLICY "allow_all_predictions" ON public.predictions
    FOR ALL TO anon, authenticated USING (true) WITH CHECK (true);

CREATE POLICY "allow_all_watchlist" ON public.watchlist
    FOR ALL TO anon, authenticated USING (true) WITH CHECK (true);

CREATE POLICY "allow_all_training" ON public.training_history
    FOR ALL TO anon, authenticated USING (true) WITH CHECK (true);

CREATE POLICY "allow_all_backtest" ON public.backtest_results
    FOR ALL TO anon, authenticated USING (true) WITH CHECK (true);

-- Verify (should return 4 rows)
SELECT schemaname, tablename, policyname, cmd
FROM pg_policies
WHERE schemaname = 'public'
ORDER BY tablename;
