-- Daily server-side limits for the other paid AI calls: text logging and the coach (REVIEW.md).
-- Same pattern as photo_usage: clients cannot read or write the table, only call claim_ai_call().

CREATE TABLE IF NOT EXISTS public.ai_usage (
  user_id uuid NOT NULL,
  day date NOT NULL,
  kind text NOT NULL CHECK (kind IN ('text', 'coach')),
  count integer NOT NULL DEFAULT 0,
  PRIMARY KEY (user_id, day, kind)
);

ALTER TABLE public.ai_usage ENABLE ROW LEVEL SECURITY;
-- No policies for authenticated: direct access is denied.
GRANT ALL ON public.ai_usage TO service_role;

CREATE OR REPLACE FUNCTION public.claim_ai_call(p_kind text, p_limit integer)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
DECLARE
  uid uuid := auth.uid();
  today date := (now() AT TIME ZONE 'Europe/Stockholm')::date;
  used integer;
BEGIN
  IF uid IS NULL THEN
    RAISE EXCEPTION 'not authenticated';
  END IF;
  IF p_kind NOT IN ('text', 'coach') THEN
    RAISE EXCEPTION 'unknown kind';
  END IF;

  INSERT INTO public.ai_usage (user_id, day, kind, count)
  VALUES (uid, today, p_kind, 0)
  ON CONFLICT (user_id, day, kind) DO NOTHING;

  SELECT count INTO used
  FROM public.ai_usage
  WHERE user_id = uid AND day = today AND kind = p_kind
  FOR UPDATE;

  IF used >= p_limit THEN
    RETURN jsonb_build_object('ok', false, 'reason', 'limit');
  END IF;

  UPDATE public.ai_usage
  SET count = count + 1
  WHERE user_id = uid AND day = today AND kind = p_kind;

  RETURN jsonb_build_object('ok', true, 'left', p_limit - used - 1);
END;
$$;

REVOKE ALL ON FUNCTION public.claim_ai_call(text, integer) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.claim_ai_call(text, integer) TO authenticated;
