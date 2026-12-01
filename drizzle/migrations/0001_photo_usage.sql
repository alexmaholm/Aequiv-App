-- Server-side fair use for AI photo analysis (REVIEW.md K1).
-- Counts new analyses per user and Swedish calendar day. Clients cannot read or write this table
-- directly; they can only call claim_photo_analysis(), which checks and increments in one step.

CREATE TABLE public.photo_usage (
  user_id uuid NOT NULL,
  day date NOT NULL,
  count integer NOT NULL DEFAULT 0,
  last_at timestamptz,
  PRIMARY KEY (user_id, day)
);

ALTER TABLE public.photo_usage ENABLE ROW LEVEL SECURITY;
-- No policies for authenticated: direct access is denied.
GRANT ALL ON public.photo_usage TO service_role;

CREATE OR REPLACE FUNCTION public.claim_photo_analysis(p_limit integer, p_cooldown_seconds integer)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
DECLARE
  uid uuid := auth.uid();
  today date := (now() AT TIME ZONE 'Europe/Stockholm')::date;
  row_count integer;
  row_last timestamptz;
  wait_s integer;
BEGIN
  IF uid IS NULL THEN
    RAISE EXCEPTION 'not authenticated';
  END IF;

  INSERT INTO public.photo_usage (user_id, day, count, last_at)
  VALUES (uid, today, 0, NULL)
  ON CONFLICT (user_id, day) DO NOTHING;

  SELECT count, last_at INTO row_count, row_last
  FROM public.photo_usage
  WHERE user_id = uid AND day = today
  FOR UPDATE;

  IF row_count >= p_limit THEN
    RETURN jsonb_build_object('ok', false, 'reason', 'limit');
  END IF;

  IF row_last IS NOT NULL THEN
    wait_s := ceil(extract(epoch FROM (row_last + make_interval(secs => p_cooldown_seconds) - now())))::integer;
    IF wait_s > 0 THEN
      RETURN jsonb_build_object('ok', false, 'reason', 'cooldown', 'waitS', wait_s);
    END IF;
  END IF;

  UPDATE public.photo_usage
  SET count = count + 1, last_at = now()
  WHERE user_id = uid AND day = today;

  RETURN jsonb_build_object('ok', true, 'left', p_limit - row_count - 1);
END;
$$;

REVOKE ALL ON FUNCTION public.claim_photo_analysis(integer, integer) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION public.claim_photo_analysis(integer, integer) TO authenticated;
