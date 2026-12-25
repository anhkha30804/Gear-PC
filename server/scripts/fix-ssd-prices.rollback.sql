-- Undo for fix-ssd-prices.sql: puts the old price back only while the corrected price is still there. From server/:
--   psql "$CATALOG_DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/fix-ssd-prices.rollback.sql
BEGIN;
\ir fix-ssd-prices.data.sql
DO $fix$
DECLARE
    done integer;
BEGIN
    UPDATE product_variants v
       SET price = f.old_price, updated_at = now()
      FROM ssd_price_fix f
     WHERE v.id = f.variant_id
       AND v.created_by = '018f0000-0000-7000-8000-000000000001'
       AND v.price = f.new_price;
    GET DIAGNOSTICS done = ROW_COUNT;
    RAISE NOTICE 'reverted: % of %', done, (SELECT count(*) FROM ssd_price_fix);
END
$fix$;
COMMIT;
