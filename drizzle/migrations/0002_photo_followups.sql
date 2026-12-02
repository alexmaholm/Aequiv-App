-- Follow-up answers also call the paid model, so they need a server-side count too (REVIEW.md K1).
-- Without it, a client could send any photo with invented answers and never claim a slot.

ALTER TABLE public.photo_usage ADD COLUMN IF NOT EXISTS followups integer NOT NULL DEFAULT 0;

CREATE OR REPLACE FUNCTION public.claim_photo_followup(p_limit integer, p_per_photo integer)
RETURNS jsonb
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public, pg_temp
AS $$
DECLARE
  uid uuid := auth.uid();
  today date := (now() AT TIME ZONE 'Europe/Stockholm')::date;
  row_count integer;
  row_followups integer;
BEGIN
  IF uid IS NULL THEN
    RAISE EXCEPTION 'not authenticated';
  END IF;

  SELECT count, followups INTO row_count, row_followups
  FROM public.photo_usage
  WHERE user_id = uid AND day = today
  FOR UPDATE;

  -- Capped by p_limit as well: a client can raise its own count by calling claim_photo_analysis
  -- directly with a huge limit, and that must not buy more follow-ups.
  IF NOT FOUND OR row_followups >= least(row_count, p_limit) * p_per_photo THEN
    RETURN jsonb_build_object('ok', false, 'reason', 'followups');
  END IF;

  UPDATE public.photo_usage
  SET followups = followups + 1
  WHERE user_id = uid AND day = today;

  RETURN jsonb_build_object('ok', true);
END;
$$;

REVOKE ALL ON FUNCTION public.claim_photo_followup(integer, integer) FROM PUBLIC, anon;
GRANT EXECUTE ON FUNCTION public.claim_photo_followup(integer, integer) TO authenticated;
