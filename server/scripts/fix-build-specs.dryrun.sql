-- Dry run for fix-build-specs.sql: changes nothing. Every row must show seed_owner = t and guard_matches = t. From server/:
--   psql "$CATALOG_DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/fix-build-specs.dryrun.sql
BEGIN;
\ir fix-build-specs.data.sql
SELECT left(p.name, 60) AS product, f.key, p.specifications -> f.key AS current, f.new_value,
       p.created_by = '018f0000-0000-7000-8000-000000000001' AS seed_owner,
       p.specifications -> f.key = f.old_value AS guard_matches
  FROM build_spec_fix f LEFT JOIN products p ON p.id = f.product_id
 ORDER BY f.key, p.name;
ROLLBACK;
