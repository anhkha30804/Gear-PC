-- Dry run for fill-searched-specs.sql: changes nothing. Expect 34, 30 and 65 listed, all of them to fill. From server/:
--   psql "$CATALOG_DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/fill-searched-specs.dryrun.sql
BEGIN;
\ir fill-searched-specs.data.sql
SELECT a.key, count(*) AS listed,
       count(*) FILTER (WHERE p.created_by = '018f0000-0000-7000-8000-000000000001' AND NOT p.specifications ? a.key) AS to_fill,
       count(*) FILTER (WHERE p.id IS NULL OR p.specifications ? a.key) AS missing_or_already_set
  FROM searched_spec a LEFT JOIN products p ON p.id = a.product_id
 GROUP BY a.key ORDER BY a.key;
ROLLBACK;
