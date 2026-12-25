-- Data for fix-build-specs.*.sql (included with \ir): 46 spec values that contradict the maker, with the old and the new
-- value. Do not run on its own. Each line names its source after "<-"; the 8 ram_slots were also checked on the makers' sites.
-- "OpenDB <path>": data from BuildCores OpenDB (https://github.com/buildcores/buildcores-open-db), licensed under
-- CC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/). Changes: values converted to this shop's keys, and
-- M.2 slots that OpenDB lists once per drive size counted once. Non-commercial use only.
CREATE TEMP TABLE build_spec_fix (product_id uuid, key text, old_value jsonb NOT NULL, new_value jsonb NOT NULL,
    PRIMARY KEY (product_id, key)) ON COMMIT PRESERVE ROWS;
INSERT INTO build_spec_fix (product_id, key, old_value, new_value) VALUES
('01a119fe-8e1a-7c82-a34c-21b4b5fbf8f6', 'm2_slots', '1'::jsonb, '2'::jsonb), -- MAINBOARD GIGABYTE B550M AORUS ELITE <- OpenDB Motherboard/53041278-b67f-4b54-a06e-d8a5b637b19f.json
('01a119fe-8e19-74f7-8b7c-9dee2a9af3b3', 'm2_slots', '1'::jsonb, '2'::jsonb), -- MAINBOARD GIGABYTE B550M AORUS ELITE AX <- OpenDB Motherboard/3814dbf3-6a3d-4490-8665-050333d32b24.json
('01a119fe-8e1a-7498-9b63-2eea7d210556', 'm2_slots', '1'::jsonb, '4'::jsonb), -- MAINBOARD GIGABYTE X670 AORUS ELITE AX <- OpenDB Motherboard/aab10d98-a7bc-460b-95be-5b1c8e73be70.json
('01a119fe-8e17-7bd5-8a7a-64d3a0ba7cea', 'm2_slots', '1'::jsonb, '2'::jsonb), -- Mainboard ASROCK B550M PRO4 <- OpenDB Motherboard/eb69638a-40e5-4e10-b550-e6780e11ec32.json
('01a119fe-8e16-7259-82b7-d3f429d58829', 'm2_slots', '1'::jsonb, '2'::jsonb), -- Mainboard ASROCK B650M-HDV/M.2 DDR5 (AMD B650, Socket A <- OpenDB Motherboard/73d6569f-3103-4de1-a194-f1a3afd2bb39.json
('01a119fe-8e17-7d46-85c2-1f62db39e9ed', 'm2_slots', '1'::jsonb, '3'::jsonb), -- Mainboard ASROCK X870 STEEL LEGEND WIFI <- OpenDB Motherboard/a417bfc1-d099-4ce5-ba1e-e75a71cb233b.json
('01a119fe-8e15-7b7a-9cb1-6f79e0f7fff6', 'm2_slots', '1'::jsonb, '3'::jsonb), -- Mainboard ASRock B650M Pro RS DDR5 <- OpenDB Motherboard/92c363b9-65ac-4955-b88b-888704569ee6.json
('01a119fe-8e16-72ab-b28b-15ddec93201a', 'm2_slots', '1'::jsonb, '4'::jsonb), -- Mainboard ASRock X870E Taichi <- OpenDB Motherboard/53cd1b07-5c00-494d-92d6-c8d9a13d4b6e.json
('01a119fe-8e0f-72b1-8435-b4e70734840d', 'm2_slots', '1'::jsonb, '4'::jsonb), -- Mainboard ASUS PRIME X870-P-CSM <- OpenDB Motherboard/7de702de-c2b6-4080-9a1b-4540d1807470.json
('01a119fe-8e0b-7989-9834-c3f2db4df45f', 'm2_slots', '1'::jsonb, '2'::jsonb), -- Mainboard GIGABYTE B850M AORUS ELITE WIFI7 ICE-P <- OpenDB Motherboard/3e2fe256-bec4-41db-b47e-4960ecbd4798.json
('01a119fe-8e17-7f4f-95e3-cb9f3ed214cf', 'm2_slots', '1'::jsonb, '4'::jsonb), -- Mainboard GIGABYTE X870 AORUS ELITE WIFI 7 <- OpenDB Motherboard/4908ca77-5a92-4784-8632-249ef7302173.json
('01a119fe-8e17-7109-80ae-db04547b9865', 'm2_slots', '1'::jsonb, '3'::jsonb), -- Mainboard GIGABYTE X870 EAGLE WIFI 7 DDR5 <- OpenDB Motherboard/818ef092-b4e5-4050-9403-16dcf7e7ffed.json
('01a119fe-8e17-78d9-8e0e-ddb12e39d43b', 'm2_slots', '1'::jsonb, '3'::jsonb), -- Mainboard GIGABYTE X870 GAMING WIFI 6 <- OpenDB Motherboard/539f541e-58b0-4d8a-918b-24b539cf412e.json
('01a119fe-8e17-79c0-8c14-db1e85c7cc71', 'm2_slots', '1'::jsonb, '3'::jsonb), -- Mainboard GIGABYTE X870 GAMING X WIFI 7 <- OpenDB Motherboard/c723ce2c-0244-4691-bdf7-b35d009a5d14.json
('01a119fe-8e0d-7d5e-91ce-1dff38bdba2e', 'm2_slots', '1'::jsonb, '4'::jsonb), -- Mainboard GIGABYTE X870E AORUS ELITE WIFI7 <- OpenDB Motherboard/93e789e1-2916-454a-a65f-2bb13f18db2e.json
('01a119fe-8e17-7273-95a4-02e4e07ffdee', 'm2_slots', '1'::jsonb, '4'::jsonb), -- Mainboard GIGABYTE X870E AORUS MASTER <- OpenDB Motherboard/212de2eb-3ed6-4967-b25d-1914ce264282.json
('01a119fe-8e17-766d-afa6-ef17120ddeab', 'm2_slots', '1'::jsonb, '4'::jsonb), -- Mainboard GIGABYTE X870E AORUS PRO <- OpenDB Motherboard/fd071db0-c961-432b-8538-fa56dde18d28.json
('01a119fe-8e14-7c6d-a144-f5fce9520809', 'm2_slots', '1'::jsonb, '4'::jsonb), -- Mainboard GIGABYTE X870E AORUS PRO ICE <- OpenDB Motherboard/2172aa2d-da83-4f8c-9b8b-345da4387773.json
('01a119fe-8e12-7db8-b5b2-27b7f498c483', 'm2_slots', '1'::jsonb, '4'::jsonb), -- Mainboard GIGABYTE Z890 EAGLE WIFI7 DDR5 <- OpenDB Motherboard/a57f280b-e721-4aeb-9449-5eb7ef9f9dde.json
('01a119fe-8e0f-73c3-a76b-bf27696f19fc', 'm2_slots', '1'::jsonb, '2'::jsonb), -- Mainboard Gigabyte B650M AORUS ELITE AX DDR5 <- OpenDB Motherboard/6074dd54-fdc7-46d1-87e4-aba51fdd387a.json
('01a119fe-8e0e-75f8-b63d-7b183954c0c2', 'm2_slots', '1'::jsonb, '3'::jsonb), -- Mainboard Gigabyte B850 AORUS Elite WiFi 7 ICE <- OpenDB Motherboard/3e8a49cf-2203-4ee7-89f8-a8a8386f7fb3.json
('01a119fe-8e0d-70fe-848e-d3947cfcb841', 'm2_slots', '1'::jsonb, '2'::jsonb), -- Mainboard Gigabyte B850M AORUS ELITE WIFI 6E DDR5 <- OpenDB Motherboard/b3268aea-838b-45f9-90f1-d2bdef0e7af2.json
('01a119fe-8e0b-7304-a62c-72aa94ac2788', 'm2_slots', '1'::jsonb, '2'::jsonb), -- Mainboard Gigabyte B850M AORUS ELITE WIFI 6E ICE <- OpenDB Motherboard/d9115896-45bd-42a2-90f2-b605d8dae24d.json
('01a119fe-8e0e-70f8-bdd0-e634fd0afc7c', 'm2_slots', '1'::jsonb, '2'::jsonb), -- Mainboard Gigabyte B850M GAMING X WIFI 6E <- OpenDB Motherboard/6e4b2f24-aea8-43e1-916c-e95b3d66f986.json
('01a119fe-8e13-7b98-9913-8e633e1f7c45', 'm2_slots', '1'::jsonb, '3'::jsonb), -- Mainboard Gigabyte B860M AORUS ELITE WIFI 6E DDR5 <- OpenDB Motherboard/007f47a7-f6d7-4be4-897b-a5c59055c20b.json
('01a119fe-8e13-7604-bb32-d357ce06858c', 'm2_slots', '1'::jsonb, '3'::jsonb), -- Mainboard Gigabyte B860M AORUS ELITE WIFI 6E ICE DDR5 <- OpenDB Motherboard/6efb715c-74b5-4f50-8948-46069e4e1307.json
('01a119fe-8e13-72fc-b21e-d3c9ea8ef2e1', 'm2_slots', '1'::jsonb, '3'::jsonb), -- Mainboard Gigabyte B860M AORUS PRO WIFI7 DDR5 <- OpenDB Motherboard/5500748e-76b5-4974-af61-0b21e3f0308b.json
('01a119fe-8e13-7962-9d57-e6f91114d9f6', 'm2_slots', '1'::jsonb, '2'::jsonb), -- Mainboard Gigabyte B860M DS3H DDR5 <- OpenDB Motherboard/6969573e-a077-4c85-b8b7-725a5412a151.json
('01a119fe-8e13-749f-9226-6f0692dfbaf2', 'm2_slots', '1'::jsonb, '2'::jsonb), -- Mainboard Gigabyte B860M EAGLE PLUS WIFI 6E DDR5 <- OpenDB Motherboard/9f021cb3-e8a1-428e-8a60-302147febfb9.json
('01a119fe-8e13-7387-86dd-063c3b2d878b', 'm2_slots', '1'::jsonb, '2'::jsonb), -- Mainboard Gigabyte B860M EAGLE WIFI6 DDR5 <- OpenDB Motherboard/db230b04-01ab-4d3a-a2ea-29cdc896e5cf.json
('01a119fe-8e0c-71b4-98ac-9c7b08029067', 'm2_slots', '1'::jsonb, '2'::jsonb), -- Mainboard Gigabyte X870M AORUS ELITE WIFI 7 <- OpenDB Motherboard/a867cdc9-4805-446d-b99d-f1ea0e971406.json
('01a119fe-8e0c-7075-bef6-3a47641e0768', 'm2_slots', '1'::jsonb, '2'::jsonb), -- Mainboard Gigabyte X870M AORUS ELITE WIFI7 ICE <- OpenDB Motherboard/546f7ddf-4152-4185-921e-39fbcc287919.json
('01a119fe-8e0f-72b5-a239-c3475c2e90c9', 'm2_slots', '1'::jsonb, '4'::jsonb), -- Mainboard Gigabyte Z890 AORUS ELITE WIFI7 ICE DDR5 <- OpenDB Motherboard/e05e4f5c-c54f-436f-8681-2cb950c6586f.json
('01a119fe-8e0f-7acd-93f3-540c1ef4775c', 'm2_slots', '1'::jsonb, '2'::jsonb), -- Mainboard MSI B760M GAMING WIFI DDR5 ( 2 Khe RAM) <- OpenDB Motherboard/d24a781a-4f71-4978-a43e-59625d5756f8.json
('01a119fe-8e1b-7ece-bf0a-3699e74acd33', 'ram_slots', '2'::jsonb, '4'::jsonb), -- MAINBOARD ASROCK Z690 EXTREME (INTEL Z690, SOCKET 1700, <- OpenDB Motherboard/6211bdbe-4ed0-427a-be3c-b9b744547d9d.json
('01a119fe-8e18-7a36-8aea-4fc3156fc72d', 'ram_slots', '4'::jsonb, '2'::jsonb), -- MAINBOARD GIGABYTE B760M H DDR4 <- OpenDB Motherboard/29730c19-fd28-417f-a72b-d321d63d4d08.json
('01a119fe-8e11-7957-b375-21489d78691b', 'ram_slots', '4'::jsonb, '2'::jsonb), -- Mainboard GIGABYTE Z890I AORUS ULTRA <- OpenDB Motherboard/80944ec8-897c-4a4f-9e72-6657127fb3c4.json
('01a119fe-8e0e-7b9c-91d4-eca90d9325bd', 'ram_slots', '2'::jsonb, '4'::jsonb), -- Mainboard Gigabyte A520M AORUS ELITE (AMD A520, Socket  <- OpenDB Motherboard/bcf3be63-c996-49fe-a0fe-923f64358503.json
('01a119fe-8e0d-7afb-9679-487a75e9d29c', 'ram_slots', '4'::jsonb, '2'::jsonb), -- Mainboard Gigabyte B760M D2H DDR4 <- OpenDB Motherboard/4c76a2b8-7b81-4809-98c9-efd7b7abce5d.json
('01a119fe-8e18-78b0-8968-7fcb041947ec', 'ram_slots', '4'::jsonb, '2'::jsonb), -- Mainboard Gigabyte B760M GAMING DDR4 <- OpenDB Motherboard/50de6a33-7682-44fc-b72d-fbeac2176f18.json
('01a119fe-8e18-7eb8-a6ae-763c37e4c967', 'ram_slots', '4'::jsonb, '2'::jsonb), -- Mainboard Gigabyte B760M GAMING WIFI PLUS DDR5 <- OpenDB Motherboard/a6919550-b1b9-4c22-9042-43af7ae0abeb.json
('01a119fe-8e13-7387-86dd-063c3b2d878b', 'ram_slots', '4'::jsonb, '2'::jsonb), -- Mainboard Gigabyte B860M EAGLE WIFI6 DDR5 <- OpenDB Motherboard/db230b04-01ab-4d3a-a2ea-29cdc896e5cf.json
('01a119fe-8e36-77a4-860c-0393bd097cb1', 'supported_form_factors', '["ITX"]'::jsonb, '["mATX", "ITX"]'::jsonb), -- CASE MÁY TÍNH GAMDIAS ATHENA M4M BLACK ARGB <- https://www.jbhifi.com.au/products/gamdias-athena-m4m-m-atx-pc-case-tempered-glass-with-3-built-in-pwm-fans
('01a119fe-8e34-7034-bf48-fe846892c43a', 'supported_form_factors', '["ITX"]'::jsonb, '["ATX", "mATX", "ITX"]'::jsonb), -- Vỏ Case Gamdias ATLAS M4 - 4 FAN ARGB (Mid Tower/ Màu Đ <- https://www.tweaktown.com/reviews/11660/gamdias-atlas-m4-mid-tower-chassis/index.html
('01a119fe-8e38-7c26-ae6a-0e1bb564a322', 'supported_form_factors', '["ITX"]'::jsonb, '["mATX", "ITX"]'::jsonb), -- Vỏ Case máy tính DeepCool CH160 PLUS Black <- https://deepcool.com/products/Cases/CH160-PLUS-Portable-M-ATX-Compact-Case/2025/21475.shtml
('01a119fe-8e38-737b-bfe9-f7744b220ab4', 'supported_form_factors', '["ITX"]'::jsonb, '["mATX", "ITX"]'::jsonb); -- Vỏ Case máy tính DeepCool CH160 PLUS WHITE <- https://deepcool.com/products/Cases/CH160-PLUS-Portable-M-ATX-Compact-Case/2025/21475.shtml
