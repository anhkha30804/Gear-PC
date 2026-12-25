-- Data for fix-part-specs.*.sql (included with \ir): 32 wrong values of 27 products, with the old and the new value. Do not run on
-- its own. Each line names its source after "<-".
CREATE TEMP TABLE part_spec_fix (product_id uuid, key text, old_value jsonb NOT NULL, new_value jsonb NOT NULL,
    PRIMARY KEY (product_id, key)) ON COMMIT PRESERVE ROWS;
INSERT INTO part_spec_fix (product_id, key, old_value, new_value) VALUES
('01a119fe-8dfe-780a-ae03-76813858e84e', 'has_integrated_graphics', 'true'::jsonb, 'false'::jsonb), -- Core Ultra 7 265KF TRAY <- https://www.intel.com/content/www/us/en/processors/processor-numbers.html (F = requires discrete graphics)
('01a119fe-8dff-7214-9e26-bec091ef0b2d', 'has_integrated_graphics', 'true'::jsonb, 'false'::jsonb), -- Core Ultra 5 245KF TRAY <- https://www.intel.com/content/www/us/en/processors/processor-numbers.html (F = requires discrete graphics)
('01a119fe-8dff-7e2b-91ee-2608df4cf67d', 'has_integrated_graphics', 'true'::jsonb, 'false'::jsonb), -- Core Ultra 5 245KF <- https://www.intel.com/content/www/us/en/processors/processor-numbers.html (F = requires discrete graphics)
('01a119fe-8dff-762c-b5a0-448ee2b6c94c', 'has_integrated_graphics', 'true'::jsonb, 'false'::jsonb), -- i9-14900KF TRAY <- https://www.intel.com/content/www/us/en/processors/processor-numbers.html (F = requires discrete graphics)
('01a119fe-8e00-749b-8334-1a506d82d29b', 'has_integrated_graphics', 'true'::jsonb, 'false'::jsonb), -- i9-14900KF <- https://www.intel.com/content/www/us/en/processors/processor-numbers.html (F = requires discrete graphics)
('01a119fe-8e00-77a2-94b9-355b8e26435a', 'has_integrated_graphics', 'true'::jsonb, 'false'::jsonb), -- i7-13700KF TRAY <- https://www.intel.com/content/www/us/en/processors/processor-numbers.html (F = requires discrete graphics)
('01a119fe-8e02-71f7-9cf4-908957dbe28c', 'has_integrated_graphics', 'true'::jsonb, 'false'::jsonb), -- i7-13700KF <- https://www.intel.com/content/www/us/en/processors/processor-numbers.html (F = requires discrete graphics)
('01a119fe-8e02-7004-bf86-81a837deb0c0', 'has_integrated_graphics', 'true'::jsonb, 'false'::jsonb), -- i3-13100F <- https://www.intel.com/content/www/us/en/processors/processor-numbers.html (F = requires discrete graphics)
('01a119fe-8e00-745e-bb4c-68b7fed28d01', 'has_integrated_graphics', 'true'::jsonb, 'false'::jsonb), -- Ryzen 5 5500 <- https://hothardware.com/reviews/amd-ryzen-7-5700x-and-ryzen-5-4500-5500-5600-benchmarks
('01a119fe-8e00-7689-a262-9cf3c7b934ee', 'has_integrated_graphics', 'true'::jsonb, 'false'::jsonb), -- Ryzen 5 5600X <- https://www.amd.com/en/products/processors/desktops/ryzen/5000-series/amd-ryzen-5-5600x.html
('01a119fe-8e00-7987-9287-f25a546abb6b', 'has_integrated_graphics', 'true'::jsonb, 'false'::jsonb), -- Ryzen 7 5700X <- https://www.amd.com/en/support/downloads/drivers.html/processors/ryzen/ryzen-5000-series/amd-ryzen-7-5700x.html
('01a119fe-8e04-7cb1-bbb0-819699aadb3a', 'has_integrated_graphics', 'true'::jsonb, 'false'::jsonb), -- Ryzen 9 5950X <- https://www.amd.com/en/products/processors/desktops/ryzen/5000-series/amd-ryzen-9-5950x.html
('01a119fe-8e04-7d22-89f0-9d74e2da17bd', 'has_integrated_graphics', 'true'::jsonb, 'false'::jsonb), -- Ryzen 9 5900X <- https://www.amd.com/en/products/processors/desktops/ryzen/5000-series/amd-ryzen-9-5900x.html
('01a119fe-8e00-7b02-9eeb-ac1c82a1dbf1', 'cores', '8'::jsonb, '20'::jsonb), -- i7-14700KF <- https://www.intel.com/content/www/us/en/products/sku/236789/intel-core-i7-processor-14700kf-33m-cache-up-to-5-60-ghz/specifications.html, product name
('01a119fe-8e03-76f9-894c-c2db46659f5d', 'cores', '8'::jsonb, '20'::jsonb), -- i7-14700KF <- https://www.intel.com/content/www/us/en/products/sku/236789/intel-core-i7-processor-14700kf-33m-cache-up-to-5-60-ghz/specifications.html, product name
('01a119fe-8e02-78ae-be7e-e678bc208374', 'cores', '8'::jsonb, '6'::jsonb), -- Ryzen 5 7600X <- product name
('01a119fe-8e02-78ae-be7e-e678bc208374', 'threads', '16'::jsonb, '12'::jsonb), -- Ryzen 5 7600X <- product name
('01a119fe-8ded-7022-8e50-2b096c1f9b68', 'vram_gb', '16'::jsonb, '8'::jsonb), -- GIGABYTE RTX 5060 Ti AERO OC 8G <- https://www.gigabyte.com/Graphics-Card/GV-N506TAERO-OC-8GD/sp
('01a119fe-8ded-7d76-88c6-f446f27f53d6', 'vram_gb', '16'::jsonb, '8'::jsonb), -- GIGABYTE RTX 5060 Ti WINDFORCE OC 8G <- product name (8G)
('01a119fe-8e21-783b-a181-43e1065bbcc4', 'form', '"desktop"'::jsonb, '"server"'::jsonb), -- RAM Samsung 16GB DDR4 2133 ECC Registered <- product name (registered memory does not run in desktop boards)
('01a119fe-8dff-7d90-9b4f-f1d06720102c', 'memory_types', '["DDR4"]'::jsonb, '["DDR4", "DDR5"]'::jsonb), -- i5-12400F TRAY <- https://www.intel.com/content/www/us/en/support/articles/000094585/processors.html
('01a119fe-8dff-70cd-9a57-ebcb50470f45', 'memory_types', '["DDR5"]'::jsonb, '["DDR4", "DDR5"]'::jsonb), -- i5-14600KF <- https://www.intel.com/content/www/us/en/support/articles/000094585/processors.html
('01a119fe-8e03-7a90-a672-94c4636e3713', 'memory_types', '["DDR5"]'::jsonb, '["DDR4", "DDR5"]'::jsonb), -- i5-14600KF <- https://www.intel.com/content/www/us/en/support/articles/000094585/processors.html
('01a119fe-8e03-76f9-894c-c2db46659f5d', 'memory_types', '["DDR5"]'::jsonb, '["DDR4", "DDR5"]'::jsonb), -- i7-14700KF <- https://www.intel.com/content/www/us/en/support/articles/000094585/processors.html
('01a119fe-8e00-7b02-9eeb-ac1c82a1dbf1', 'memory_types', '["DDR5"]'::jsonb, '["DDR4", "DDR5"]'::jsonb), -- i7-14700KF <- https://www.intel.com/content/www/us/en/support/articles/000094585/processors.html
('01a119fe-8e00-7e0b-b710-4be42034a620', 'memory_types', '["DDR4"]'::jsonb, '["DDR4", "DDR5"]'::jsonb), -- i3-12100F TRAY <- https://www.intel.com/content/www/us/en/support/articles/000094585/processors.html
('01a119fe-8e00-757a-93a0-30a4d9e4f250', 'memory_types', '["DDR4"]'::jsonb, '["DDR4", "DDR5"]'::jsonb), -- i7-12700 <- https://www.intel.com/content/www/us/en/support/articles/000094585/processors.html
('01a119fe-8e00-7938-b3a0-be4bc1d63840', 'memory_types', '["DDR4"]'::jsonb, '["DDR4", "DDR5"]'::jsonb), -- i7-12700 TRAY <- https://www.intel.com/content/www/us/en/support/articles/000094585/processors.html
('01a119fe-8e02-71f7-9cf4-908957dbe28c', 'memory_types', '["DDR5"]'::jsonb, '["DDR4", "DDR5"]'::jsonb), -- i7-13700KF <- https://www.intel.com/content/www/us/en/support/articles/000094585/processors.html
('01a119fe-8e00-77a2-94b9-355b8e26435a', 'memory_types', '["DDR5"]'::jsonb, '["DDR4", "DDR5"]'::jsonb), -- i7-13700KF TRAY <- https://www.intel.com/content/www/us/en/support/articles/000094585/processors.html
('01a119fe-8e03-7422-9893-f1aaadffd8cd', 'memory_types', '["DDR4"]'::jsonb, '["DDR4", "DDR5"]'::jsonb), -- i9-12900KS <- https://www.intel.com/content/www/us/en/support/articles/000094585/processors.html
('01a119fe-8e03-7f92-85ed-639eb1b3955b', 'memory_types', '["DDR5"]'::jsonb, '["DDR4", "DDR5"]'::jsonb); -- i9-13900KS <- https://www.intel.com/content/www/us/en/support/articles/000094585/processors.html
