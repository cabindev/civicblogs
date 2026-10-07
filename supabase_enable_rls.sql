-- Enable Row Level Security on every table in public.
-- Django connects as `postgres` (BYPASSRLS), so the app is unaffected.
-- With no policies, the anon/authenticated API roles get no access.
DO $$
DECLARE r record;
BEGIN
  FOR r IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' LOOP
    EXECUTE format('ALTER TABLE public.%I ENABLE ROW LEVEL SECURITY', r.tablename);
  END LOOP;
END $$;
