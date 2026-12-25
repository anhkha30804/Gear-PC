-- Corrects 46 wrong spec values the PC compatibility rules read: M.2 slots, RAM slots and board sizes a case takes. Every change
-- is guarded by the old value, so a value edited since is left alone and a rerun changes nothing. Run once per database after
-- review (dry run: fix-build-specs.dryrun.sql, undo: fix-build-specs.rollback.sql, notes in README.md). From server/:
--   psql "$CATALOG_DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/fix-build-specs.sql
BEGIN;
\ir fix-build-specs.data.sql
DO $fix$
DECLARE
    fix record;
    step integer;
    done integer := 0;
BEGIN
    -- One product can have two fixes, so each is its own UPDATE
    FOR fix IN SELECT * FROM build_spec_fix LOOP
        UPDATE products
           SET specifications = jsonb_set(specifications, ARRAY[fix.key], fix.new_value), updated_at = now()
         WHERE id = fix.product_id
           AND created_by = '018f0000-0000-7000-8000-000000000001'
           AND specifications -> fix.key = fix.old_value;
        GET DIAGNOSTICS step = ROW_COUNT;
        done := done + step;
    END LOOP;
    RAISE NOTICE 'applied: % of %', done, (SELECT count(*) FROM build_spec_fix);
END
$fix$;
COMMIT;
