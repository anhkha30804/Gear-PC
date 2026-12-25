-- Corrects the price of 2 Samsung SSDs that cost less than smaller drives of the same model. Every change is guarded by the old
-- price, so a price edited since is left alone and a rerun changes nothing. Run once per database after review (dry run:
-- fix-ssd-prices.dryrun.sql, undo: fix-ssd-prices.rollback.sql, notes in README.md). From server/:
--   psql "$CATALOG_DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/fix-ssd-prices.sql
BEGIN;
\ir fix-ssd-prices.data.sql
DO $fix$
DECLARE
    done integer;
BEGIN
    UPDATE product_variants v
       SET price = f.new_price, updated_at = now()
      FROM ssd_price_fix f
     WHERE v.id = f.variant_id
       AND v.created_by = '018f0000-0000-7000-8000-000000000001'
       AND v.price = f.old_price;
    GET DIAGNOSTICS done = ROW_COUNT;
    RAISE NOTICE 'applied: % of %', done, (SELECT count(*) FROM ssd_price_fix);
END
$fix$;
COMMIT;
