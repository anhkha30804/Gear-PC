-- Fills spec keys that the PC compatibility rules need and that 159 seed-owned products lack: M.2 slots, power supply size,
-- power supply sizes a case takes, cases sold with a power supply, and graphics card power connectors. It only ADDS absent
-- keys; an existing key is never overwritten, so a rerun changes nothing. Run once per database after review (dry run:
-- fill-build-specs.dryrun.sql, undo: fill-build-specs.rollback.sql, notes in README.md). From server/:
--   psql "$CATALOG_DATABASE_URL" -v ON_ERROR_STOP=1 -f scripts/fill-build-specs.sql
BEGIN;
\ir fill-build-specs.data.sql
-- Three keys are new. A product can only be saved in the admin page when its category defines the key, so define them first.
INSERT INTO attribute_definitions (key, display_name, data_type, allowed_values, filterable, comparable)
SELECT v.key, v.display_name, v.data_type, v.allowed_values::jsonb, false, true
  FROM (VALUES
    ('psu_form_factor', 'Kích thước nguồn', 'ENUM', '["ATX", "SFX", "SFX-L"]'),
    ('supported_psu_form_factors', 'Chuẩn nguồn hỗ trợ', 'LIST', '["ATX", "SFX", "SFX-L"]'),
    ('psu_included', 'Kèm sẵn nguồn', 'BOOLEAN', NULL)
  ) AS v(key, display_name, data_type, allowed_values)
 WHERE NOT EXISTS (SELECT 1 FROM attribute_definitions a WHERE a.key = v.key);
INSERT INTO category_attributes (category_id, attribute_id, required, display_order)
SELECT c.id, a.id, false, v.display_order
  FROM (VALUES
    ('psu', 'psu_form_factor', 7),
    ('case', 'supported_psu_form_factors', 8),
    ('case', 'psu_included', 9)
  ) AS v(category, key, display_order)
  JOIN categories c ON c.seo_name = v.category
  JOIN attribute_definitions a ON a.key = v.key
ON CONFLICT (category_id, attribute_id) DO NOTHING;
DO $fix$
DECLARE
    seed_owner CONSTANT uuid := '018f0000-0000-7000-8000-000000000001';
    patch_total integer;
    patched integer;
BEGIN
    SELECT count(*) INTO patch_total FROM build_spec_patch;
    UPDATE products p
       SET specifications = COALESCE(p.specifications, '{}'::jsonb) || (
               SELECT jsonb_object_agg(e.key, e.value)
                 FROM jsonb_each(m.spec_add) e
                WHERE NOT (COALESCE(p.specifications, '{}'::jsonb) ? e.key)),
           updated_at = now()
      FROM build_spec_patch m
     WHERE p.id = m.product_id
       AND p.created_by = seed_owner
       AND EXISTS (SELECT 1 FROM jsonb_object_keys(m.spec_add) k
                    WHERE NOT (COALESCE(p.specifications, '{}'::jsonb) ? k));
    GET DIAGNOSTICS patched = ROW_COUNT;
    RAISE NOTICE 'products patched: % of % in the patch list (the rest were already complete, missing, or not seed-owned)', patched, patch_total;
END
$fix$;
COMMIT;
