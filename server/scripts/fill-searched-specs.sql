-- Fills 129 spec values the PC compatibility rules read and that were still missing: M.2 slots of 34 mainboards, the power
-- supply sizes 65 cases take and the longest supply 30 cases take. It only ADDS an absent key, so a rerun changes nothing. Run
-- after fill-build-specs.sql, once per database (dry run: fill-searched-specs.dryrun.sql, undo: fill-searched-specs.rollback.sql).
-- From server/:
--   psql "$CATALOG_DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/fill-searched-specs.sql
BEGIN;
\ir fill-searched-specs.data.sql
DO $fix$
DECLARE
    fix record;
    step integer;
    done integer := 0;
BEGIN
    -- One product can have two values, so each is its own UPDATE
    FOR fix IN SELECT * FROM searched_spec LOOP
        UPDATE products
           SET specifications = COALESCE(specifications, '{}'::jsonb) || jsonb_build_object(fix.key, fix.value), updated_at = now()
         WHERE id = fix.product_id
           AND created_by = '018f0000-0000-7000-8000-000000000001'
           AND NOT (COALESCE(specifications, '{}'::jsonb) ? fix.key);
        GET DIAGNOSTICS step = ROW_COUNT;
        done := done + step;
    END LOOP;
    RAISE NOTICE 'applied: % of %', done, (SELECT count(*) FROM searched_spec);
END
$fix$;
COMMIT;
