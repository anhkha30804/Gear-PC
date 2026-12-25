-- Fills the power supply size the PC compatibility rules need with an ASSUMED "ATX" on 81 power supplies and 139 cases that
-- lack it. It only ADDS an absent key, so a rerun changes nothing. Needs fill-build-specs.sql first (it defines the two keys).
-- Run once per database (dry run: assume-atx-psu-size.dryrun.sql, undo: assume-atx-psu-size.rollback.sql, notes in README.md).
-- From server/:
--   psql "$CATALOG_DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/assume-atx-psu-size.sql
BEGIN;
\ir assume-atx-psu-size.data.sql
DO $fix$
DECLARE
    done integer;
BEGIN
    UPDATE products p
       SET specifications = COALESCE(p.specifications, '{}'::jsonb) || jsonb_build_object(a.key, a.value), updated_at = now()
      FROM assumed_psu_size a
     WHERE p.id = a.product_id
       AND p.created_by = '018f0000-0000-7000-8000-000000000001'
       AND NOT (COALESCE(p.specifications, '{}'::jsonb) ? a.key);
    GET DIAGNOSTICS done = ROW_COUNT;
    RAISE NOTICE 'applied: % of %', done, (SELECT count(*) FROM assumed_psu_size);
END
$fix$;
COMMIT;
