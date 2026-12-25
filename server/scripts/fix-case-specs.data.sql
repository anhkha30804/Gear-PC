-- Data for fix-case-specs.*.sql (included with \ir): 12 wrong size values of 5 cases, with the old and the new value. Do not run on
-- its own. Each line names its source after "<-".
CREATE TEMP TABLE case_spec_fix (product_id uuid, key text, old_value jsonb NOT NULL, new_value jsonb NOT NULL,
    PRIMARY KEY (product_id, key)) ON COMMIT PRESERVE ROWS;
INSERT INTO case_spec_fix (product_id, key, old_value, new_value) VALUES
('01a119fe-8e39-7e94-bbd3-6b278d96e528', 'supported_form_factors', '["ATX", "mATX", "ITX"]'::jsonb, '["mATX", "ITX"]'::jsonb), -- JONSBO T7 BLACK <- https://www.jonsbo.com/en/products/T7Black.html
('01a119fe-8e39-7e94-bbd3-6b278d96e528', 'max_gpu_length_mm', '350'::jsonb, '280'::jsonb), -- JONSBO T7 BLACK <- https://www.jonsbo.com/en/products/T7Black.html (255-280)
('01a119fe-8e39-7e94-bbd3-6b278d96e528', 'max_cooler_height_mm', '160'::jsonb, '165'::jsonb), -- JONSBO T7 BLACK <- https://www.caseking.de/en/jonsbo-t7-pc-case-mid-tower-matx-tempered-glass-black/GEJB-175.html
('01a119fe-8e39-75cb-aef5-f70d01ac9f89', 'supported_form_factors', '["ATX", "mATX", "ITX"]'::jsonb, '["mATX", "ITX"]'::jsonb), -- JONSBO T7 SILVER <- https://www.jonsbo.com/en/products/T7Black.html
('01a119fe-8e39-75cb-aef5-f70d01ac9f89', 'max_gpu_length_mm', '350'::jsonb, '280'::jsonb), -- JONSBO T7 SILVER <- https://www.jonsbo.com/en/products/T7Black.html (255-280)
('01a119fe-8e39-75cb-aef5-f70d01ac9f89', 'max_cooler_height_mm', '160'::jsonb, '165'::jsonb), -- JONSBO T7 SILVER <- https://www.caseking.de/en/jonsbo-t7-pc-case-mid-tower-matx-tempered-glass-black/GEJB-175.html
('01a119fe-8e40-7b0c-8846-f4d8a139bdd9', 'supported_form_factors', '["mATX", "ITX"]'::jsonb, '["ATX", "mATX", "ITX"]'::jsonb), -- HYTE Y40 Snow White <- https://hyte.com/y40
('01a119fe-8e40-7b0c-8846-f4d8a139bdd9', 'max_gpu_length_mm', '330'::jsonb, '422'::jsonb), -- HYTE Y40 Snow White <- https://www.newegg.ca/hyte-atx-mid-tower-abs-steel-tempered-glass-cases-y40-snow-white/p/N82E16811737009
('01a119fe-8e40-7b0c-8846-f4d8a139bdd9', 'max_cooler_height_mm', '160'::jsonb, '183'::jsonb), -- HYTE Y40 Snow White <- https://www.newegg.ca/hyte-atx-mid-tower-abs-steel-tempered-glass-cases-y40-snow-white/p/N82E16811737009
('01a119fe-8e41-7de3-93cc-5601e24b4d16', 'max_gpu_length_mm', '310'::jsonb, '200'::jsonb), -- Segotep Slath Mini ITX <- https://www.newegg.com/p/9SIBGX1JA26888, https://memoryzone.com.vn/case-may-tinh-segotep-slath-mini-itx-silver-sg-slath-mini
('01a119fe-8e41-7de3-93cc-5601e24b4d16', 'max_cooler_height_mm', '130'::jsonb, '122'::jsonb), -- Segotep Slath Mini ITX <- https://www.newegg.com/p/9SIBGX1JA26888, https://memoryzone.com.vn/case-may-tinh-segotep-slath-mini-itx-silver-sg-slath-mini
('01a119fe-8e38-7bb9-84d9-9d5ac12e6f1b', 'max_cooler_height_mm', '70'::jsonb, '67'::jsonb); -- XiKii FF07 ROG <- https://shop.pegasus.hk/products/225610/ (one shop only)
