-- Dry run for assume-atx-psu-size.sql: changes nothing. Expect 81 / 81 / 0 and 139 / 139 / 0. From server/:
--   psql "$CATALOG_DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/assume-atx-psu-size.dryrun.sql
BEGIN;
\ir assume-atx-psu-size.data.sql
SELECT a.key, count(*) AS listed,
       count(*) FILTER (WHERE p.created_by = '018f0000-0000-7000-8000-000000000001' AND NOT p.specifications ? a.key) AS to_fill,
       count(*) FILTER (WHERE p.id IS NULL OR p.specifications ? a.key) AS missing_or_already_set
  FROM assumed_psu_size a LEFT JOIN products p ON p.id = a.product_id
 GROUP BY a.key ORDER BY a.key;
ROLLBACK;
