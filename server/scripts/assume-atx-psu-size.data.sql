-- Data for assume-atx-psu-size.*.sql (included with \ir). Do not run on its own. These 220 values are ASSUMED, not taken from a
-- maker: a power supply whose name does not say SFX is ATX (81), and a case that takes an ATX mainboard takes an ATX power
-- supply (139). The owner approved them on 2026-12-25. When a maker's page says otherwise, correct the product.
CREATE TEMP TABLE assumed_psu_size (product_id uuid PRIMARY KEY, key text NOT NULL, value jsonb NOT NULL) ON COMMIT PRESERVE ROWS;
INSERT INTO assumed_psu_size (product_id, key, value) VALUES
('01a119fe-8e2d-71f7-b768-a61dfa8afc3c', 'psu_form_factor', '"ATX"'::jsonb), -- BỘ NGUỒN MÁY TÍNH AIGO MODEL DK750 750W, APFC, 85+ EFICIENCY
('01a119fe-8e2b-7b64-ad36-a899b01084c3', 'psu_form_factor', '"ATX"'::jsonb), -- NGUỒN MÁY TÍNH SSTC 550F 550W
('01a119fe-8e2d-7db9-93c4-3b254aaa197e', 'psu_form_factor', '"ATX"'::jsonb), -- NGUỒN  ASUS ROG THOR - 1600T GAMING TITANIUM - 1600W ( 80 PL
('01a119fe-8e2f-7480-984d-71cb26a8dbae', 'psu_form_factor', '"ATX"'::jsonb), -- NGUỒN ASUS ROG THOR 1200P2 GAMING ( 80 PLUS PALTINUM/MÀU ĐEN
('01a119fe-8e2e-79c3-8754-fcc16777b480', 'psu_form_factor', '"ATX"'::jsonb), -- NGUỒN JETEK  550 ELITE V2 550W
('01a119fe-8e29-728c-8cb3-2f8fb3dbf483', 'psu_form_factor', '"ATX"'::jsonb), -- NGUỒN MIK C650B - 650W 80PLUS BRONZE
('01a119fe-8e2e-72bd-a36e-35d038edcdbe', 'psu_form_factor', '"ATX"'::jsonb), -- NGUỒN MÁY TÍNH AIGO CK650 PRO 80+ EFICIENCY - 650W (CÁP DẸT)
('01a119fe-8e2e-7121-bbd8-b0d0406c22d1', 'psu_form_factor', '"ATX"'::jsonb), -- NGUỒN MÁY TÍNH AIGO VK650 - 650W (80 PLUS/ ACTIVE PFC/ SINGL
('01a119fe-8e30-7258-b293-73d52b8d4483', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn  ASUS ROG THOR - 1000P2 GAMING Platinum - 1000W ( 80 P
('01a119fe-8e31-7ae2-832b-cd3743a45192', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn  ASUS TUF GAMING 750W Bronze  ( Màu Đen/80 Plus Bronze
('01a119fe-8e2d-7c5d-8e95-ab3a05d9faea', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn  máy tính ACER AC1000 PCIe 5.0 1000W Full Modular (80 
('01a119fe-8e2d-72d8-9c0e-742cb13c8c99', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn ANTEC 1000W CSK PRO EC (ATX 3.1, PCIE 5.1)
('01a119fe-8e2e-7a10-aad6-fdd118384801', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn ANTEC ZEN 500 (500W / 230v / Non-Modular)
('01a119fe-8e30-741b-9c09-f035f23be0ae', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn ASUS TUF Gaming 1000W GOLD PCI GEN 5.0 - 80 Plus Gold
('01a119fe-8e30-7162-9f34-a90aff82eaf4', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn ASUS TUF Gaming 850W GOLD PCI GEN 5.0 - 80 Plus Gold
('01a119fe-8e30-7133-8e32-5783eccc6716', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Antec CUPRUM STRIKE CSK 550W 80 Plus Bronze
('01a119fe-8e2b-7e90-94ac-08c2d3bda036', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Antec GSK850 850W (80 Plus Gold / Full-Modular / ATX 3
('01a119fe-8e30-767b-b099-fe1347b83aaf', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Antec Zen 600–Non Modular
('01a119fe-8e29-79e1-a2d3-76dbd7574cc8', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Antec Zen 700-Non Modular
('01a119fe-8e31-79a8-bda4-41407f6a35d2', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Asus ROG Strix 750W Gold - 750W 80 Plus Gold Full Modu
('01a119fe-8e2b-7e02-9b1c-bd95fbb141f6', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Asus Rog Thor 3000W Titanium III Edition 20 (ATX 3.1/ 
('01a119fe-8e2c-71d5-b97f-b64c77376590', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Corsair RM1000e PCIe 5.0 1000w 80 Plus Gold
('01a119fe-8e30-76bd-b6a6-9e6439d12309', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Corsair RM750e PCIe 5.0 750w 80 Plus Gold
('01a119fe-8e2d-760a-9412-de4c256ebe56', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Corsair RM850e PCIe 5.0 850w 80 Plus Gold
('01a119fe-8e2c-75fe-b1f3-bb1bcaddd2ff', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn FSP HV PRO 650W  (80 Plus Bronze/DÂY LIỀN/EU/ĐEN (PPA6
('01a119fe-8e2c-7a6f-9975-02e5261a194f', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn FSP HV PRO 85+ 650W WHITE (80 Plus Bronze/ATX 3.1/EU/T
('01a119fe-8e2c-7e42-a258-2d0db1c1803d', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn FSP VITA 850GD PPA8504703 GOLD/DÂY LIỀN/US/ĐEN
('01a119fe-8e2c-736b-8c3e-2125b9a0916c', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn GIGABYTE P650SS 650w (80 plus Silver, ATX 3.0)
('01a119fe-8e29-7271-a376-b015c381a429', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Gamdias Helious M2-850B 850W Black - 80 Plus Silver (P
('01a119fe-8e30-7776-8d21-157139c73280', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Gigabyte UD750GM 750W (80 PLUS GOLD/ Full Modular)
('01a119fe-8e30-7a89-9cfc-b2208e49d23a', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Gigabyte UD850GM 850W (80 PLUS GOLD/ Full Modular )
('01a119fe-8e30-7b03-b979-a3e269a307dd', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Máy Tính 1000W Super Flower Leadex Platinum (80 Plus P
('01a119fe-8e2f-74cb-ac35-05bad60a3350', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Máy Tính 750W Super Flower Leadex III Gold ARGB Black 
('01a119fe-8e2f-7801-ae27-af39d294500f', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Máy Tính 850W Super Flower Leadex III Gold ARGB Black 
('01a119fe-8e2d-7ee8-9456-2f63b124c114', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Máy Tính AIGO VK750 - 750W (85 Plus/ Active PFC/ Singl
('01a119fe-8e29-7a60-9f8c-839d9db2ef9b', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Máy Tính ANTEC CUPRUM STRIKE CSK750 (750w, 80 Plus Bro
('01a119fe-8e30-774b-9e13-3d2eb4d70d0d', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Máy Tính ANTEC NeoECO NE850G (850w, 80 Plus Gold, modu
('01a119fe-8e2c-7194-a73b-2e0ef4f7a568', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Máy Tính ASUS ROG Thor 1200W Platinum III Hatsune Miku
('01a119fe-8e29-79f3-a3f5-e82a36aa531d', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Máy Tính MIK C750B 750W PLUS BRONZE
('01a119fe-8e2f-7eb4-a115-d50beacc8942', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Máy Tính MSI A1000G 1000W PCIE 5.0 ( 80 PLUS GOLD / FU
('01a119fe-8e2f-719f-a906-91600cc94ce2', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Máy Tính Super Flower LEADEX III GOLD 850W PCIe 5.0 WH
('01a119fe-8e2f-726e-8e0d-bd39b30ba3a6', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Máy Tính Super Flower Leadex III Gold 850W PCIe 5.0
('01a119fe-8e2e-70fd-a593-732f61c1b014', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Máy Tính Super Flower Leadex Platinum 1200W PCIe 5.0 (
('01a119fe-8e2f-73b4-95a6-52045d4ecdb8', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Máy Tính Super Flower Leadex VI Platinum Pro 850W PCIe
('01a119fe-8e2e-789b-837a-fd8854758267', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Máy Tính Super Flower VI Platinum Pro 1000W PCIe 5.0 W
('01a119fe-8e2b-7069-891d-ff5a4860faa7', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Máy Tính Super Flower Zillion DB 650W 80Plus Bronze
('01a119fe-8e2a-7696-9454-261c77d5d165', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Máy Tính Super Flower Zillion DB 750W 80Plus Bronze
('01a119fe-8e2e-7830-874f-d786eaffbb8e', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn SEGOTEP KL1250W White - 1250W - 80 Plus Gold - Full Mo
('01a119fe-8e2d-7b4f-94db-9aea090ba6e4', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Segotep GN850W ATX 3.1 (80 Plus Gold/ Non Modular/ PCI
('01a119fe-8e2c-7cce-8944-0cf56769ffe0', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn Thermaltake TOUGHPOWER GT 1200W (80 Plus Gold | ATX 3.
('01a119fe-8e2c-7ce6-b154-66fc06f94ed2', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính AIGO GB650 - 650W (80 Plus Bronze/Màu Đen)
('01a119fe-8e2d-7dfb-b296-f57620ab6d8f', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính AIGO GB750 - 750W (80 Plus Bronze/Màu Đen)
('01a119fe-8e30-733b-8ce1-71a95925f8e2', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính ANTEC Meta V550 (550W | Non-Modular)
('01a119fe-8e2c-7eef-8e21-7f570d21af63', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính ASUS PRIME 650B (650W, 80 Plus Bronze, Non-mo
('01a119fe-8e2c-78e5-b175-de6b630f47b3', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính ASUS PRIME 750B (750W, 80 Plus Bronze, Non-mo
('01a119fe-8e2f-7cd3-8ef4-439fb9c18777', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính ASUS ROG STRIX 1000W Gold Aura White Edition 
('01a119fe-8e2b-7146-b4b1-9a32d8acc986', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính ASUS ROG STRIX GAMING 1200P (1200W, ATX 3.1, 
('01a119fe-8e2c-7ca8-8287-cb8f52a1d0a4', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính Antec CSK750DC 750W 80 Plus Bronze
('01a119fe-8e2d-7ca2-b1ac-440863f547c5', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính Asus ROG THOR 1200W Platinum III
('01a119fe-8e29-7d0e-918e-4fcc1f02247e', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính Cooler Master Elite Gold 850W | Full Modular,
('01a119fe-8e2d-7741-853d-2aaef35417d1', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính DARKFLASH PMT1050 GOLD - 1050W (80 Plus Gold 
('01a119fe-8e2d-7e0e-9f6a-cf8ae0eba078', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính Darkflash PMT850 850W ( ATX3.1 & PCIe 5.1,  8
('01a119fe-8e2b-7443-94dd-76e3fbe1db80', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính Einarex AXIS MASTER L1 650W 80 Plus Bronze Se
('01a119fe-8e2b-7c08-bbcb-9380b2175be8', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính FSP VIC BD 750 750W 80 Plus Bronze
('01a119fe-8e2b-7e40-86bb-c22ef7989103', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính FSP VIC WD 650 650W 80 Plus White
('01a119fe-8e29-78b9-9f7e-38adea35f40c', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính Gamdias AURA GP550 550W - 80 PLUS White
('01a119fe-8e29-7ced-b90b-2d908fd6609a', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính Gamdias AURA GP750 750W - 80 PLUS White
('01a119fe-8e2d-7106-b0a4-babd076f08ac', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính Gigabyte P750BS 750W (80 Plus Bronze, GP-P750
('01a119fe-8e2e-7f89-b19b-490f1e9ab5a7', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính Jetek MaxWatt MW650 650W
('01a119fe-8e2e-7b71-8582-d3f3690ec9b8', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính Jetek MaxWatt MW750 750W
('01a119fe-8e2c-7d9d-9bfc-d6a7e18b6db1', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính MSI MAG A850GL - 850w ( ATX 3.0, PCIe 5.0, Fu
('01a119fe-8e2a-74a4-9a04-5275b9ac7620', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính Super Flower LEADEX VIII Platinum PRO 1000W A
('01a119fe-8e2a-7f35-8b85-4bf10b7e6b33', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính Super Flower LEADEX VIII Platinum PRO 1000W A
('01a119fe-8e29-78d8-9b63-ce6ee92a09a4', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính Super Flower LEADEX VIII Platinum PRO 1200W A
('01a119fe-8e29-7b90-b6cc-4aa9644e6a20', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính Super Flower LEADEX VIII Platinum PRO 1200W A
('01a119fe-8e29-7f49-8494-93fbc2696246', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính Super Flower Leadex Titanium 2200W ATX 3.1 Bl
('01a119fe-8e2a-72c5-ba54-ccdc4b255404', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính Super Flower ZILLION DB Bronze 750W ATX 3.1 (
('01a119fe-8e2e-7ff0-8d43-474e11f19088', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính Thermalright TB-850S 850W (80 Plus Bronze, AT
('01a119fe-8e2b-71e9-9396-eef994ecf412', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính Thermalright TR-KG850 850W 80 Plus Gold
('01a119fe-8e30-719b-bb8a-af8a638ac577', 'psu_form_factor', '"ATX"'::jsonb), -- Nguồn máy tính Xigmatek X-POWER III 650 - 600W
('01a119fe-8e31-7e32-ab5d-6d6134c5c47c', 'psu_form_factor', '"ATX"'::jsonb), -- XIGMATEK X-POWER X-350
('01a119fe-8e49-758b-8e99-275d851b8d53', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Antec NX300
('01a119fe-8e37-7550-81c8-d778f604df50', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- CASE XIGMATEK AQUA ML Arctic
('01a119fe-8e37-7289-90f7-b797cbb379d2', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- CASE XIGMATEK AQUA ML BLACK
('01a119fe-8e49-71e7-be29-e74f1f6d1e90', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Case Cooler Master COSMOS C700P
('01a119fe-8e49-72a8-a74e-2860d1c0dd6c', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Case Cooler Master MASTERCASE H500P
('01a119fe-8e49-7021-aab6-6e0ed78317f2', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Case LIAN-LI Alpha PC-A550W
('01a119fe-8e49-70a3-a08d-db4b0be10b36', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Case LIAN-LI PC-O11 DYNAMIC Black
('01a119fe-8e47-73c8-b70d-e1f22099ecf1', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Case NZXT H500I SMART MATX CASE (MATTE WHITE/ BLACK)
('01a119fe-8e42-7d59-ae7d-55b5faf684b3', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Case NZXT H9 Elite Black (3 fan RGB)
('01a119fe-8e42-7b61-b3fe-268bf0089e72', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Case NZXT H9 Elite White (3 fan RGB)
('01a119fe-8e42-7dc7-be2c-d98c96247ef6', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Case NZXT H9 Flow Black
('01a119fe-8e42-7ef2-aeaf-0f9dc6fd2ccc', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Case NZXT H9 Flow White
('01a119fe-8e47-73cd-be75-2a6be1f2eeaf', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Case Vitra X1 Pro V2
('01a119fe-8e49-7dbc-b329-1fda4934b795', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Case Xigmatek Venom X (NO FAN)
('01a119fe-8e34-7b29-857a-dd586ad9a189', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Copy VỎ CASE GAMDIAS AURA GC15 ARGB CAAURAGC15WHGA (MID TOWE
('01a119fe-8e44-7ed1-8b7d-0d3729c7e0eb', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Thùng máy Case Galax Revolution-01W Mid-Tower White ATX
('01a119fe-8e47-7414-b1fb-30f916c9960c', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ CASE GIGABYTE AORUS C700 GLASS
('01a119fe-8e34-7d1d-93f2-e5786148a487', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- VỎ CASE GAMDIAS AURA GC15 ARGB CAAURAGC15BLGA (MID TOWER, BL
('01a119fe-8e3f-75dc-8d89-067dd2c7235e', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- VỎ CASE HYTE Y70 - BLACK (ATX/MID TOWER/MÀU ĐEN)
('01a119fe-8e3e-7469-b636-a1489be21821', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- VỎ CASE HYTE Y70 - WHITE WHITE (ATX/MID TOWER/MÀU TRẮNG)
('01a119fe-8e39-7e94-bbd3-6b278d96e528', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- VỎ CASE JONSBO T7 BLACK
('01a119fe-8e39-75cb-aef5-f70d01ac9f89', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- VỎ CASE JONSBO T7 SILVER
('01a119fe-8e3e-71ed-9f99-6165620e1bc5', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- VỎ CASE JONSBO TK-2 BLACK (ATX/MID TOWER/MÀU ĐEN)
('01a119fe-8e3e-7eac-b901-ac303852f26d', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- VỎ CASE JONSBO TK-2 WHITE (ATX/MID TOWER/TRẮNG)
('01a119fe-8e37-71b3-a9a0-9fe30b67ee2f', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- VỎ CASE JUNGLE LEOPARD AS-01 BLACK - No Fan (ATX/ Màu Đen)
('01a119fe-8e37-72d7-ad12-345f2802169f', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- VỎ CASE JUNGLE LEOPARD AS-01 WHITE- No Fan (ATX/ Màu Trắng)
('01a119fe-8e3d-7e5e-8709-e94b1e380c96', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- VỎ CASE MONTECH KING 95 BLUE (ATX/MID TOWER/MÀU XANH)
('01a119fe-8e36-7dc6-9f46-0f8513188bda', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- VỎ CASE PC JONSBO TK-4 BLACK
('01a119fe-8e37-795d-a951-037696627b2f', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- VỎ CASE PC JONSBO TK-4 WHITE
('01a119fe-8e3e-7fb6-b57e-e07283caa8c2', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- VỎ CASE XIGMATEK ENDORPHIN AIR ARTIC(EATX/MID TOWER/MÀU TRẮN
('01a119fe-8e38-7e75-83e7-433554288a56', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- VỎ CASE XIGMATEK PANO II
('01a119fe-8e37-77a6-8463-f76481fc7f46', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- VỎ CASE XIGMATEK PANO II ARCTIC
('01a119fe-8e3e-7dcf-bf12-794ee2bce2d0', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- VỎ CASE XIGMATEK SKY 3F (ATX/MID TOWER/MÀU ĐEN)
('01a119fe-8e49-774c-a48d-e61762e48d0f', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- VỎ CASE XIGMATEK VENOM R
('01a119fe-8e37-73fc-b7d6-524d9ecba3f6', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ CASE MAGIC GA-02 PRO CURVED (ATX)
('01a119fe-8e3f-7567-b308-d1853ad7613d', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case ANTEC 1FT Performance
('01a119fe-8e40-74bc-b027-389392425857', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case Antec AX20
('01a119fe-8e40-7757-8ada-883fe9a569da', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case Antec NX291
('01a119fe-8e41-7187-a606-27f536da50a1', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case Asus ROG Hyperion GR701  (Full Tower / Màu Đen )
('01a119fe-8e44-7343-ac7b-634608919ab6', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case Asus TUF Gaming GT301 (Mid Tower/ Màu Đen/ Led ARGB)
('01a119fe-8e41-7f24-8628-96eab810c643', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case Corsair 4000D Airflow TG Black (Mid Tower/Màu Đen)
('01a119fe-8e41-7466-8b37-83bbccb46e1e', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case Corsair 4000D Airflow TG White (Mid Tower/Màu Trắng)
('01a119fe-8e37-7428-9dc5-bad7516eb5b0', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case ES Gaming Aircraft 007 Ultra-Cool Display Black (Sẵn
('01a119fe-8e36-7504-aa8e-1d9dedea4c7f', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case Fractal Design North Chalk White TG Clear Tint (ATX/
('01a119fe-8e36-7ffd-a65d-43f4197ba122', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case Fractal Design North Charcoal Black TG Dark (ATX/Mid
('01a119fe-8e40-746a-81cc-028542c9cc23', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case HYTE Y40 Black (ATX, 2 Fan, Cable PCIe 4.0)
('01a119fe-8e40-735f-9aa1-e77946ab1ffa', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case HYTE Y40 Black White (ATX, 2 Fan, Cable PCIe 4.0)
('01a119fe-8e3f-772c-b44d-c8a3d2948e68', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case HYTE Y60 Mid-Tower (Black)
('01a119fe-8e3f-73f5-9490-d7cb44ccec4b', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case HYTE Y60 Mid-Tower (White)
('01a119fe-8e3e-7e71-9dc3-e9c5e74f7d50', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case Jonsbo TK-3 Black
('01a119fe-8e3e-7e72-bdcb-8f4221a3b43d', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case Jonsbo TK-3 WHITE
('01a119fe-8e43-7887-a6f5-e60d7791c483', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case MIK LV07 – BLACK (Mid Tower/ Màu Đen)
('01a119fe-8e44-782e-aec7-f80187b19d71', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case MIK TN10 Mid Tower
('01a119fe-8e44-79ed-8ee6-370c12fb0f91', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case MSI MAG SHIELD 110R (Mid Tower/Màu Đen/ Kèm 2 Fan )
('01a119fe-8e48-72f7-885d-4dd479c4b4f1', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case MSI MAG VAMPIRIC 100L (ATX) RGB STRIP
('01a119fe-8e48-7117-abbe-f385ea92c15d', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case MSI MPG GUNGNIR 110M
('01a119fe-8e44-707d-9c6b-598bc6bc4347', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case MSI MPG SEKIRA 100P
('01a119fe-8e47-725c-b95b-49a8c20ff10b', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case NZXT H510 Elite (Mid Tower/Màu Trắng)
('01a119fe-8e47-7997-be2f-70a1bf51db6a', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case NZXT H510 Elite (Mid Tower/Màu Đen)
('01a119fe-8e48-799e-86be-1c7706e7eac9', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case NZXT H510 MATTE (Mid Tower/Màu Trắng)
('01a119fe-8e48-79a5-b50b-57d12154ef25', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case NZXT H510 MATTE (Mid Tower/Màu Đen)
('01a119fe-8e48-73ae-bacf-b22d0f18e2ff', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case NZXT H510i (Mid Tower/Màu Trắng)
('01a119fe-8e47-7f1a-bf66-0f09dde18dd0', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case NZXT H510i (Mid Tower/Màu Đen)
('01a119fe-8e47-75d2-9497-01063d8d2e6a', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case NZXT H510i (Mid Tower/Màu Đen/Đỏ)
('01a119fe-8e48-78cb-812b-592c525cdac0', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case NZXT H710 MATTE (Mid Tower/Màu Trắng)
('01a119fe-8e48-7501-841c-e96767c4125a', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case NZXT H710i SMART Case (Mid Tower/Màu Trắng)
('01a119fe-8e3a-7feb-b6b3-385fe0651ac1', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case Phanteks Evolv X2 Tempered Glass, DRGB, Matte White 
('01a119fe-8e3b-7d60-9508-73503bdaab6b', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case Phanteks Evolv X2 Tempered Glass, DRGB, Satin Black 
('01a119fe-8e40-7f04-b944-3beb61cf7dff', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case Techware VXR TG
('01a119fe-8e47-7f12-9c69-4f8e0a39ca57', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case Thermaltake A700 Aluminum Tempered Glass Edition  (F
('01a119fe-8e46-7916-8cb6-87ba0c2abfb5', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case Thermaltake AH T600  (Full Tower/Màu Đen )
('01a119fe-8e46-7cda-a076-a8b84729dc32', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case Thermaltake AH T600 Snow  (Full Tower/Màu Trắng )
('01a119fe-8e44-7c16-a1b1-ab609f659d5f', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case XIGMATEK DUKE 3F (EN49080) - ATX, 2 SIDE TEMPERED GL
('01a119fe-8e3e-7db6-812b-8ba88b4f087e', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case Xigmatek Anubis Pro 4FX - Kèm 4 FAN LED RGB
('01a119fe-8e36-7d2a-bf8b-7bbada236765', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case Xigmatek Heaven E-ATX (Black)
('01a119fe-8e35-7b2b-9621-a36cc5591172', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case Xigmatek Moon ML DGT 3AF
('01a119fe-8e35-75d3-aee8-b5762763e292', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Case Xigmatek Moon ML DGT Arctic
('01a119fe-8e48-7567-a565-246971b085ae', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ GIGABYTE C200 GLASS Gaming Case
('01a119fe-8e34-7805-aad2-09fed49c8b66', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Máy Tính GAMDIAS ATLAS P6 CG ARGB (Mid-Tower, Black)
('01a119fe-8e3e-7be6-833a-8b18db9f1d9d', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ Xigmatek ENDORPHIN AIR Black (EATX/MID TOWER/MÀU ĐEN)
('01a119fe-8e39-7c02-b35e-5d2a0acc74e3', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case ANTEC C3 Basic (ATX/Màu đen)
('01a119fe-8e44-72b9-8f8e-6fbe5def6756', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case Cooler Master MasterBox MB600L V2
('01a119fe-8e4a-7c5f-b504-c9b900361c0b', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case CoolerMaster MASTERBOX TD500 TG MESH BLACK ARGB
('01a119fe-8e4a-71c1-95a2-c071b85aacf4', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case CoolerMaster MASTERBOX TD500 TG MESH WHITE ARGB
('01a119fe-8e4a-7713-b6aa-cbe8f367f71b', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case E-DRA Da Vinci LED RGB
('01a119fe-8e4a-78f8-a2b1-cabf89379ba1', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case Gigabyte Aorus C300 Glass
('01a119fe-8e3a-7c71-bb62-3134e520d15b', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case Jonsbo D400 Black
('01a119fe-8e3a-7eab-91c7-c565b7d61318', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case Jonsbo D400 WHITE
('01a119fe-8e48-77c2-80e6-37de8967ade3', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case Jonsbo U4 Black Edition (Mid Tower/Màu Đen)
('01a119fe-8e48-7c1c-a3f7-4f7492f18da9', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case Jonsbo U4 Silver Edition (Mid Tower/Màu Bạc)
('01a119fe-8e44-7047-a58f-b6b707607647', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case KENOO ESPORT K300 3F - Màu Đen ( 3 fan led RGB rainb
('01a119fe-8e38-79ec-8d6f-25aa21792eb0', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case Lian Li O11 VISION Compact - Black (ATX/Mid Tower/Mà
('01a119fe-8e38-7b03-92d1-c36f47054d89', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case Lian Li O11 VISION Compact - White (ATX/Mid Tower/Mà
('01a119fe-8e38-71ca-b1c0-9be6f60594d8', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case Lian Li O11D mini V2 Flow Black
('01a119fe-8e38-7364-836d-b22a6d3603f9', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case Lian Li O11D mini V2 Flow White
('01a119fe-8e47-79b4-83b0-86539ef6b8df', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case MSI MAG Forge 100R
('01a119fe-8e43-7615-b121-1ada55a1d13f', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case NZXT H7 Elite (Mid Tower / Màu Trắng)
('01a119fe-8e43-7259-9e13-41f9529f467d', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case NZXT H7 Elite (Mid Tower / Màu Đen)
('01a119fe-8e49-7b5e-bf4f-65cac3747d6b', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case SAMA 3301
('01a119fe-8e4a-7644-8a32-36e4526385cd', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case SAMA 3305
('01a119fe-8e40-7f8e-8578-a45128677a0d', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case SAMA 3708 - 3 Fan RGB
('01a119fe-8e4a-7616-95bf-ae6a602bbac3', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case SAMA W03
('01a119fe-8e46-76e4-9c72-99d2dc3f8a35', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case Thermaltake V250 Black ARGB Tempered Glass (Mid +4 F
('01a119fe-8e43-7b6a-b568-54374f12def2', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case XIGMATEK AQUA III ARTIC WHITE
('01a119fe-8e42-73da-9e2a-2d4921d100c5', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case XIGMATEK AQUA III BLACK
('01a119fe-8e3c-76b9-8918-514f266e4ae9', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case XIGMATEK CUBI II ARTIC (eATX/Màu Trắng/không fan)
('01a119fe-8e3c-7acd-9b8e-562e0613dfd6', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case XIGMATEK CUBI II BLACK  (eATX/Màu Đen/không fan)
('01a119fe-8e34-7856-8977-8d73234b9715', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case XIGMATEK DYNAMIC ML - EN91134
('01a119fe-8e34-76d4-8964-39e24bb5bbba', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case XIGMATEK DYNAMIC ML ARCTIC - EN91141
('01a119fe-8e43-7aaf-adde-c31b704f42da', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case XIGMATEK GAMING X 3FX
('01a119fe-8e3c-7b7a-85d7-cab1a87e8b7f', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case XIGMATEK META (eATX/Màu Đen/không fan)
('01a119fe-8e3c-798f-a47e-4826d668d555', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case XIGMATEK META ARTIC (eATX/Màu Trắng/không fan)
('01a119fe-8e39-7a57-8666-df6cc4461226', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case XIGMATEK XA-20 (ATX)
('01a119fe-8e39-7590-abd0-2d4c42887c67', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case XIGMATEK XA-22 (ATX)
('01a119fe-8e44-7fae-b463-c793c30c0fee', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case XIGMATEK XA-24 - ATX
('01a119fe-8e46-7904-b323-a351de0cd0df', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case Xigmatek AERO ARTIC 2 - 2 Fan RGB
('01a119fe-8e4a-76ef-b8d2-23d88f4eb954', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case Xigmatek Nemesis Black
('01a119fe-8e4a-728d-a394-bc9bbfbd4746', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case Xigmatek Nemesis White
('01a119fe-8e48-752c-991a-0adf797624df', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case Xigmatek Perseus
('01a119fe-8e4a-7fcf-94a3-bbbc477fa84b', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case Xigmatek TRIPLE X
('01a119fe-8e4a-7e09-b064-e29f7e0ae8f6', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ case xigmatek AQUARIUS PLUS - BLACK- EN43330
('01a119fe-8e47-73de-af15-535df6736946', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ máy tính Corsair iCUE 4000X RGB TG Black
('01a119fe-8e47-709f-b7d1-421b1c639fb7', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ máy tính Corsair iCUE 4000X RGB TG White
('01a119fe-8e42-7982-99de-6744c380e184', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ máy tính NZXT H5 Elite Black   (Mid Tower/Màu Đen)
('01a119fe-8e42-75ef-9945-13d8c1e3bb0e', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ máy tính NZXT H5 Elite White   (Mid Tower/Màu Trắng)
('01a119fe-8e42-7fad-9743-f0a1db525a34', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ máy tính NZXT H5 Flow Black   (Mid Tower/Màu Đen)
('01a119fe-8e42-7b15-942c-cd3082fcb6ff', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ máy tính NZXT H5 Flow White   (Mid Tower/Màu Trắng)
('01a119fe-8e41-7208-a733-c1357fbf12aa', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ máy tính NZXT H7 Elite Black  (Mid Tower/Màu Đen)
('01a119fe-8e41-7d60-93ec-ff1e74723207', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ máy tính NZXT H7 Elite White  (Mid Tower/Màu Trắng)
('01a119fe-8e42-770b-9d51-c375f19cf32e', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ máy tính NZXT H7 Flow Black  (Mid Tower/Màu Đen)
('01a119fe-8e42-7c61-8d37-8cd3bdc8dda7', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- Vỏ máy tính NZXT H7 Flow White  (Mid Tower/Màu Trắng)
('01a119fe-8e43-7ebd-a6c0-06278e886983', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- XIGMATEK AQUARIUS S - ARTIC
('01a119fe-8e43-70c8-8484-0c300632407c', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- XIGMATEK AQUARIUS S - BLACK (EN46508)
('01a119fe-8e43-7dfb-b0a0-67578c31dec5', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- XIGMATEK NYA 3F (EN49516) - ATX, 2 SIDE TEMPERED GLASS, KÈM 
('01a119fe-8e4a-79bc-aff0-2c5ce7888b10', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- XIGMATEK VENOM (EN41497)
('01a119fe-8e43-79b2-b139-11b5b53b8f20', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- XIGMATEK VERA (EN45730) - PREMIUM GAMING E-ATX
('01a119fe-8e43-7bf5-a7aa-f356b135da86', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- XIGMATEK X BATTLESHIP (EN47635) - PREMIUM GAMING ATX, ARGB L
('01a119fe-8e43-7fdd-a4d6-3bdf01630ce1', 'supported_psu_form_factors', '["ATX"]'::jsonb), -- XIGMATEK X7 BLACK (EN46218) - PREMIUM GAMING E-ATX
('01a119fe-8e43-74e6-bcfa-bc276387fd3b', 'supported_psu_form_factors', '["ATX"]'::jsonb); -- XIGMATEK X7 WHITE (EN46225) - PREMIUM GAMING E-ATX
