-- Undo for fill-searched-specs.sql: removes a value only while it is still the one that script wrote. From server/:
--   psql "$CATALOG_DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/fill-searched-specs.rollback.sql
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
           SET specifications = specifications - fix.key, updated_at = now()
         WHERE id = fix.product_id
           AND created_by = '018f0000-0000-7000-8000-000000000001'
           AND specifications -> fix.key = fix.value;
        GET DIAGNOSTICS step = ROW_COUNT;
        done := done + step;
    END LOOP;
    RAISE NOTICE 'reverted: % of %', done, (SELECT count(*) FROM searched_spec);
END
$fix$;
COMMIT;
