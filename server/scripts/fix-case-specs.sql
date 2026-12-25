-- Corrects 12 wrong size values of 5 cases (Jonsbo T7 in two colours, HYTE Y40 Snow White, Segotep Slath, XiKii FF07). Every change
-- is guarded by the old value, so a value edited since is left alone and a rerun changes nothing. Run once per database after
-- review (dry run: fix-case-specs.dryrun.sql, undo: fix-case-specs.rollback.sql, notes in README.md). From server/:
--   psql "$CATALOG_DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/fix-case-specs.sql
BEGIN;
\ir fix-case-specs.data.sql
DO $fix$
DECLARE
    fix record;
    step integer;
    done integer := 0;
BEGIN
    -- One product can have two fixes, so each is its own UPDATE
    FOR fix IN SELECT * FROM case_spec_fix LOOP
        UPDATE products
           SET specifications = jsonb_set(specifications, ARRAY[fix.key], fix.new_value), updated_at = now()
         WHERE id = fix.product_id
           AND created_by = '018f0000-0000-7000-8000-000000000001'
           AND specifications -> fix.key = fix.old_value;
        GET DIAGNOSTICS step = ROW_COUNT;
        done := done + step;
    END LOOP;
    RAISE NOTICE 'applied: % of %', done, (SELECT count(*) FROM case_spec_fix);
END
$fix$;
COMMIT;
