-- Dry run for fix-ssd-prices.sql: changes nothing. Both rows must show seed_owner = t and guard_matches = t. From server/:
--   psql "$CATALOG_DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/fix-ssd-prices.dryrun.sql
BEGIN;
\ir fix-ssd-prices.data.sql
SELECT left(p.name, 60) AS product, v.sku, v.price AS current, f.new_price,
       v.created_by = '018f0000-0000-7000-8000-000000000001' AS seed_owner,
       v.price = f.old_price AS guard_matches
  FROM ssd_price_fix f
  LEFT JOIN product_variants v ON v.id = f.variant_id
  LEFT JOIN products p ON p.id = v.product_id
 ORDER BY p.name;
ROLLBACK;
