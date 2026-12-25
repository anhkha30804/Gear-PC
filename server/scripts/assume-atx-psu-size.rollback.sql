-- Undo for assume-atx-psu-size.sql: removes the assumed value only while it is still the assumed one. It cannot tell a value
-- that someone has since confirmed as ATX. From server/:
--   psql "$CATALOG_DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/assume-atx-psu-size.rollback.sql
BEGIN;
\ir assume-atx-psu-size.data.sql
DO $fix$
DECLARE
    done integer;
BEGIN
    UPDATE products p
       SET specifications = p.specifications - a.key, updated_at = now()
      FROM assumed_psu_size a
     WHERE p.id = a.product_id
       AND p.created_by = '018f0000-0000-7000-8000-000000000001'
       AND p.specifications -> a.key = a.value;
    GET DIAGNOSTICS done = ROW_COUNT;
    RAISE NOTICE 'reverted: % of %', done, (SELECT count(*) FROM assumed_psu_size);
END
$fix$;
COMMIT;
