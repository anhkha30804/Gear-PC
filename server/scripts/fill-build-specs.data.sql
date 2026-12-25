-- Data for fill-build-specs.*.sql (included with \ir): 159 products, one missing spec key each, used by the PC
-- compatibility rules. Do not run on its own. Each line names its source after "<-".
-- "OpenDB <path>": data from BuildCores OpenDB (https://github.com/buildcores/buildcores-open-db), licensed under
-- CC BY-NC-SA 4.0 (https://creativecommons.org/licenses/by-nc-sa/4.0/). Changes: values converted to this shop's keys, and
-- M.2 slots that OpenDB lists once per drive size counted once. Non-commercial use only.
CREATE TEMP TABLE build_spec_patch (product_id uuid PRIMARY KEY, spec_add jsonb NOT NULL) ON COMMIT PRESERVE ROWS;
INSERT INTO build_spec_patch (product_id, spec_add) VALUES
('01a119fe-8e19-7e9f-a831-a05102926ca9', '{"m2_slots": 2}'::jsonb), -- MAINBOARD ASROCK B760M PRO RS/D4 WIFI <- OpenDB Motherboard/ba7f9641-6032-466a-83cd-f36c183ed13f.json
('01a119fe-8e19-7978-bc0c-42f180af0392', '{"m2_slots": 3}'::jsonb), -- MAINBOARD ASROCK B760M STEEL LEGEND WIFI DDR5 <- OpenDB Motherboard/713246bf-f5c3-432b-8c25-f3e241da4ee6.json
('01a119fe-8e1b-7ece-bf0a-3699e74acd33', '{"m2_slots": 3}'::jsonb), -- MAINBOARD ASROCK Z690 EXTREME (INTEL Z690, SOCKET 1700, <- OpenDB Motherboard/6211bdbe-4ed0-427a-be3c-b9b744547d9d.json
('01a119fe-8e1c-7276-9a75-b6a43c33eda8', '{"m2_slots": 5}'::jsonb), -- MAINBOARD ASROCK Z790 STEEL LEGEND WIFI DDR5 <- OpenDB Motherboard/8f54a3ae-8c4b-44d7-acce-9da874c14b98.json
('01a119fe-8e1d-7322-9310-0760fb67f12e', '{"m2_slots": 5}'::jsonb), -- MAINBOARD ASUS ROG MAXIMUS Z790 FORMULA DDR5 <- OpenDB Motherboard/3284b7cf-3d77-4e3c-82e8-2006b15cc4a0.json
('01a119fe-8e19-7cd0-849d-dc0efd5279fe', '{"m2_slots": 2}'::jsonb), -- MAINBOARD ASUS ROG STRIX B760-G GAMING WIFI DDR5 <- OpenDB Motherboard/6ac6f8eb-9c83-4bc0-b73e-2e224b467757.json
('01a119fe-8e0c-7a60-850b-ddab1bf3fb8f', '{"m2_slots": 4}'::jsonb), -- MAINBOARD ASUS TUF GAMING Z790 PLUS WIFI DDR5 <- OpenDB Motherboard/46f5089d-42dc-4076-9067-e4ac490075ae.json
('01a119fe-8e16-7f4d-a7b5-d29d96e5a9db', '{"m2_slots": 3}'::jsonb), -- MAINBOARD GIGABYTE B650 AORUS ELITE AX DDR5 <- OpenDB Motherboard/0d3fe988-d94b-4b8e-b6e9-0b050c88ec91.json
('01a119fe-8e16-750f-85b2-d57c97f50cbb', '{"m2_slots": 3}'::jsonb), -- MAINBOARD GIGABYTE B650 AORUS PRO AX DDR5 <- OpenDB Motherboard/4e201f81-35fb-46eb-a668-cc4051e5cced.json
('01a119fe-8e16-7e0b-9e45-b2da2aa1ef7c', '{"m2_slots": 3}'::jsonb), -- MAINBOARD GIGABYTE B650 GAMING X AX DDR5 <- OpenDB Motherboard/d86e45c3-7e70-4f99-bcbf-5e5769b92fbd.json
('01a119fe-8e16-7095-a9f1-491d21e6f46e', '{"m2_slots": 2}'::jsonb), -- MAINBOARD GIGABYTE B650M GAMING X AX DDR5 <- OpenDB Motherboard/97735108-6f9a-4d76-80ff-6243b66d00b7.json
('01a119fe-8e1b-7c9f-b7b2-d881931a5191', '{"m2_slots": 2}'::jsonb), -- MAINBOARD GIGABYTE B760 DS3H AX DDR4 <- OpenDB Motherboard/341a6053-c6e8-412d-bb8b-62005965d470.json
('01a119fe-8e18-705e-96d5-5140f2499b6f', '{"m2_slots": 3}'::jsonb), -- MAINBOARD GIGABYTE B760 GAMING X DDR4 <- OpenDB Motherboard/a1e74888-734b-40d4-bfb1-576af92e256a.json
('01a119fe-8e18-7c97-87ed-d3b2455a601e', '{"m2_slots": 2}'::jsonb), -- MAINBOARD GIGABYTE B760M AORUS ELITE DDR5 <- OpenDB Motherboard/0fb5232c-2cc9-4c83-9481-654d4db0fed5.json
('01a119fe-8e18-7a0e-bf74-4d012b5a8a9b', '{"m2_slots": 2}'::jsonb), -- MAINBOARD GIGABYTE B760M AORUS PRO AX DDR4 <- OpenDB Motherboard/daa1430d-7bd9-440a-b3b1-f2c7da0c7edc.json
('01a119fe-8e18-7c92-b849-c44bd9b618b5', '{"m2_slots": 2}'::jsonb), -- MAINBOARD GIGABYTE B760M AORUS PRO AX DDR5 <- OpenDB Motherboard/8af6e492-9016-4206-9077-4fbc6fd30200.json
('01a119fe-8e18-7a36-8aea-4fc3156fc72d', '{"m2_slots": 2}'::jsonb), -- MAINBOARD GIGABYTE B760M H DDR4 <- OpenDB Motherboard/29730c19-fd28-417f-a72b-d321d63d4d08.json
('01a119fe-8e1b-7606-b7d9-35b391ca704a', '{"m2_slots": 5}'::jsonb), -- MAINBOARD GIGABYTE Z790 AERO G <- OpenDB Motherboard/220e3303-8e5b-4110-a5ea-2c9e153f1ed4.json
('01a119fe-8e1b-7795-83ad-4a9a15210fd4', '{"m2_slots": 4}'::jsonb), -- MAINBOARD GIGABYTE Z790 AORUS ELITE AX​ DDR5 <- OpenDB Motherboard/3f542394-55eb-4bcb-9b7f-ea1d362c67fc.json
('01a119fe-8e1b-745f-9bcf-aa28d82e859f', '{"m2_slots": 4}'::jsonb), -- MAINBOARD GIGABYTE Z790 AORUS ELITE DDR4 <- OpenDB Motherboard/484c2c72-7720-4c7e-9949-3f8a7542499a.json
('01a119fe-8e1b-74ed-924c-8388d8b7ea36', '{"m2_slots": 4}'::jsonb), -- MAINBOARD GIGABYTE Z790 AORUS ELITE X WIFI 7 DDR5 <- OpenDB Motherboard/160eec6c-3699-4649-912e-2f43286086b1.json
('01a119fe-8e1b-7c41-8f70-c168dfe273a1', '{"m2_slots": 4}'::jsonb), -- MAINBOARD GIGABYTE Z790 AORUS ELITE​ DDR5 <- OpenDB Motherboard/2a5f4f79-47b7-4613-af67-48f2f123e9c5.json
('01a119fe-8e1b-7bd6-a9a1-332a8c7af856', '{"m2_slots": 5}'::jsonb), -- MAINBOARD GIGABYTE Z790 AORUS MASTER DDR5 <- OpenDB Motherboard/c15a93cd-932e-43ef-8971-0a0da2b76441.json
('01a119fe-8e1b-79fd-91f4-220482deb4d5', '{"m2_slots": 5}'::jsonb), -- MAINBOARD GIGABYTE Z790 AORUS PRO X DDR5 <- OpenDB Motherboard/5ca78502-1d4b-443c-8df6-497212527b34.json
('01a119fe-8e1b-7e4a-b46a-e4f7715ba99c', '{"m2_slots": 5}'::jsonb), -- MAINBOARD GIGABYTE Z790 AORUS XTREME X DDR5 <- OpenDB Motherboard/44dac7a9-faf2-4df2-b0f2-2d46a1099867.json
('01a119fe-8e1c-7607-ae5c-02583cbbc698', '{"m2_slots": 3}'::jsonb), -- MAINBOARD GIGABYTE Z790 D DDR4 <- OpenDB Motherboard/96eee9c4-483f-4390-b26b-b2ccb8289a0d.json
('01a119fe-8e0d-7671-920a-13b1b760178b', '{"m2_slots": 3}'::jsonb), -- MAINBOARD GIGABYTE Z790 EAGLE AX DDR5 <- OpenDB Motherboard/e3ecee22-bc68-4823-9ec3-01299e439dbc.json
('01a119fe-8e1b-7c78-8821-c55f1c051c1e', '{"m2_slots": 4}'::jsonb), -- MAINBOARD GIGABYTE Z790 GAMING X DDR5 <- OpenDB Motherboard/1cd8c368-f789-4498-b3cd-a2db0dc3f09f.json
('01a119fe-8e1b-7cad-a3f3-79a945abdb38', '{"m2_slots": 2}'::jsonb), -- MAINBOARD GIGABYTE Z790 S DDR4 <- OpenDB Motherboard/aa00b6de-374f-4efd-911c-cb06a47ad03b.json
('01a119fe-8e1b-7e29-84fb-bdbeabc22246', '{"m2_slots": 3}'::jsonb), -- MAINBOARD GIGABYTE Z790 S WIFI DDR4 <- OpenDB Motherboard/4abdb66b-ad4c-488b-9a84-b9663337369e.json
('01a119fe-8e1c-7d4a-942a-cbf6310924c9', '{"m2_slots": 3}'::jsonb), -- MAINBOARD GIGABYTE Z790 UD AX​ DDR5 <- OpenDB Motherboard/b83f18b5-82fb-4b5e-ab47-a6ba40dbcedc.json
('01a119fe-8e1b-78e7-9010-472b862f6ff0', '{"m2_slots": 3}'::jsonb), -- MAINBOARD GIGABYTE Z790 UD DDR5 <- OpenDB Motherboard/bd01b18d-09a4-4eda-b7dd-3be9822ab529.json
('01a119fe-8e0f-71c0-ada7-7a727aeea334', '{"m2_slots": 3}'::jsonb), -- MAINBOARD GIGABYTE Z790M AORUS ELITE AX DDR5 <- OpenDB Motherboard/f65770c6-e950-4fcf-b0f7-9d59c9c951b3.json
('01a119fe-8e1b-7ffe-a6cd-322ff80ed345', '{"m2_slots": 3}'::jsonb), -- MAINBOARD GIGABYTE Z790M AORUS ELITE DDR5 <- OpenDB Motherboard/60d1918c-b17a-466d-a29a-33b059a4137d.json
('01a119fe-8e19-71b0-92c4-0b66923255cc', '{"m2_slots": 2}'::jsonb), -- Mainboard  ASUS ROG STRIX B760-G GAMING WIFI D4 <- OpenDB Motherboard/b2a77294-4eaa-42c3-a982-1aa53176fecd.json
('01a119fe-8e16-7684-b245-c7534f03ff92', '{"m2_slots": 2}'::jsonb), -- Mainboard ASROCK B650M Pro RS WIFI DDR5 <- OpenDB Motherboard/34782783-8f5d-413e-a676-b59ca50069c9.json
('01a119fe-8e1d-73f6-9b94-cd3fd21a96e6', '{"m2_slots": 2}'::jsonb), -- Mainboard ASROCK B660M PRO RS (Intel B660, Socket 1700, <- OpenDB Motherboard/45dab551-6deb-4458-90c6-360dcc347c57.json
('01a119fe-8e1d-7fe3-88c8-1b33e8e40e49', '{"m2_slots": 2}'::jsonb), -- Mainboard ASROCK B660M STEEL LEGEND (Intel B660, Socket <- OpenDB Motherboard/41fe7de9-3371-4864-8b30-6b9dff220d9e.json
('01a119fe-8e1c-7539-ac77-d879ec56b7c3', '{"m2_slots": 4}'::jsonb), -- Mainboard ASROCK Z790 PRO RS/D4 <- OpenDB Motherboard/407a4772-1eb4-4df6-b095-1ed77cd9e160.json
('01a119fe-8e0f-7b0a-b2dc-859a34c94654', '{"m2_slots": 4}'::jsonb), -- Mainboard ASROCK Z890 PRO RS WIFI DDR5 <- OpenDB Motherboard/5a61cb1a-9432-4ca9-b5e0-c622d8129e7a.json
('01a119fe-8e0f-7568-8cbb-4e4d35cb48b9', '{"m2_slots": 3}'::jsonb), -- Mainboard ASROCK Z890 STEEL LEGEND WIFI DDR5 <- OpenDB Motherboard/b91f34ff-63dc-4904-8cb7-d0c230d6d08d.json
('01a119fe-8e0b-7321-a11b-492b154069b9', '{"m2_slots": 2}'::jsonb), -- Mainboard ASRock B760M Pro RS/D4 <- OpenDB Motherboard/33a8da01-cff3-46ec-8ca7-9435c85cc200.json
('01a119fe-8e0f-7ccd-944c-a9d14c15e061', '{"m2_slots": 3}'::jsonb), -- Mainboard ASRock X870 Pro RS Wifi <- OpenDB Motherboard/cfe01b2c-e9fd-429a-974a-29b672a06a08.json
('01a119fe-8e0b-74e6-b25e-830875b5dfbf', '{"m2_slots": 2}'::jsonb), -- Mainboard ASUS PRIME B550M-A (AMD B550, Socket AM4,m- A <- OpenDB Motherboard/39abfe36-9ead-4db7-bf8d-8960f6c7250e.json
('01a119fe-8e1d-7ecc-95a9-f731850979d5', '{"m2_slots": 4}'::jsonb), -- Mainboard ASUS ROG MAXIMUS Z790 APEX <- OpenDB Motherboard/dce835fb-6bdd-46c3-93a1-6eb14e11f029.json
('01a119fe-8e19-7410-9185-873281b0fc01', '{"m2_slots": 3}'::jsonb), -- Mainboard ASUS ROG STRIX B760-A GAMING WIFI D4 <- OpenDB Motherboard/257f4d1d-f571-4c99-ad8d-cd86e75d5d35.json
('01a119fe-8e19-7d84-be4d-646225577a59', '{"m2_slots": 3}'::jsonb), -- Mainboard ASUS ROG STRIX B760-F GAMING WIFI DDR5 <- OpenDB Motherboard/b1ff9fae-7b16-43b7-8d57-35d72343c80d.json
('01a119fe-8e0e-77a9-9594-eb8a74027c5e', '{"m2_slots": 4}'::jsonb), -- Mainboard ASUS ROG STRIX B850-A GAMING WIFI <- OpenDB Motherboard/c5644c26-96b1-47a7-b293-3975d0cc0aa0.json
('01a119fe-8e17-7fa2-a327-1808ab8c062f', '{"m2_slots": 4}'::jsonb), -- Mainboard ASUS TUF GAMING X670E-PLUS WIFI <- OpenDB Motherboard/d14182a6-f887-484e-bc30-bc989b6556a6.json
('01a119fe-8e14-7ec6-b56d-b6a5d7101b45', '{"m2_slots": 3}'::jsonb), -- Mainboard Asrock X870 Pro RS DDR5 <- OpenDB Motherboard/9ec74274-1ff5-4301-b13e-66e756a80fca.json
('01a119fe-8e17-7c58-b34c-0c58367230db', '{"m2_slots": 4}'::jsonb), -- Mainboard GIGABYTE X870 AORUS ELITE WIFI7 ICE <- OpenDB Motherboard/e362d641-0dc7-438f-91ad-682f8b1de03e.json
('01a119fe-8e1b-7509-b842-69051621d0cf', '{"m2_slots": 3}'::jsonb), -- Mainboard GIGABYTE Z790 EAGLE DDR5 <- OpenDB Motherboard/8e4f3b17-2a34-4168-8fd6-dc0ea1e05870.json
('01a119fe-8e0d-7405-82a1-31bd895e7979', '{"m2_slots": 5}'::jsonb), -- Mainboard GIGABYTE Z890 AERO G <- OpenDB Motherboard/15c4236e-2d0c-40a7-b128-6df4a8d888b7.json
('01a119fe-8e17-7047-852f-b29ecddad890', '{"m2_slots": 4}'::jsonb), -- Mainboard GIGABYTE Z890 AORUS ELITE WF7 ICE <- OpenDB Motherboard/e05e4f5c-c54f-436f-8681-2cb950c6586f.json
('01a119fe-8e10-740b-8706-7572ef1ac9f1', '{"m2_slots": 4}'::jsonb), -- Mainboard GIGABYTE Z890 AORUS ELITE WIFI7 <- OpenDB Motherboard/b5b40649-d47f-4d1d-a722-d24c5a57731e.json
('01a119fe-8e12-7d9e-8f3c-c12bcf258cae', '{"m2_slots": 4}'::jsonb), -- Mainboard GIGABYTE Z890 GAMING X WIFI7 DDR5 <- OpenDB Motherboard/fb4c3096-1675-4c7b-bc40-04950bf27c4e.json
('01a119fe-8e10-7073-8803-15942ed3aa25', '{"m2_slots": 4}'::jsonb), -- Mainboard GIGABYTE Z890 UD <- OpenDB Motherboard/2147c65c-6a58-4bf1-9868-bca1f1d48af3.json
('01a119fe-8e10-7ad7-a9f6-9fa8c39dec77', '{"m2_slots": 3}'::jsonb), -- Mainboard GIGABYTE Z890 UD WIFI6E <- OpenDB Motherboard/e42bbee7-9467-45c0-8f1c-ff1cb854d519.json
('01a119fe-8e11-7957-b375-21489d78691b', '{"m2_slots": 2}'::jsonb), -- Mainboard GIGABYTE Z890I AORUS ULTRA <- OpenDB Motherboard/80944ec8-897c-4a4f-9e72-6657127fb3c4.json
('01a119fe-8e0e-73da-93d9-de56c06dafa9', '{"m2_slots": 3}'::jsonb), -- Mainboard GIGABYTE Z890M AORUS ELITE WIFI7 <- OpenDB Motherboard/12347946-3c35-4f66-bf2f-265cd2142da5.json
('01a119fe-8e0c-7977-af93-7effa02359d1', '{"m2_slots": 3}'::jsonb), -- Mainboard GIGABYTE Z890M AORUS ELITE WIFI7 ICE <- OpenDB Motherboard/6609d629-967f-4053-b38b-16ce0edf24ab.json
('01a119fe-8e10-7365-b9e4-93cece965f7a', '{"m2_slots": 3}'::jsonb), -- Mainboard GIGABYTE Z890M GAMING X <- OpenDB Motherboard/8bd4b569-0b15-4c8b-b4f6-df532990a99d.json
('01a119fe-8e18-7bd9-a991-56a6e977c301', '{"m2_slots": 3}'::jsonb), -- Mainboard Gigabyte B760 AORUS MASTER DDR4 <- OpenDB Motherboard/e3c42c1c-c1cf-4488-b432-8b0bcdeaaac8.json
('01a119fe-8e18-7662-b4e1-df48741365fe', '{"m2_slots": 3}'::jsonb), -- Mainboard Gigabyte B760 Aorus Elite AX DDR4 <- OpenDB Motherboard/ba977bb1-bec5-40a7-bb1e-dfb63e913213.json
('01a119fe-8e18-7332-b95f-a5244e8b8855', '{"m2_slots": 2}'::jsonb), -- Mainboard Gigabyte B760M AORUS ELITE AX DDR4 <- OpenDB Motherboard/8e495d36-f68e-4676-84e0-a24ed7fdb6b9.json
('01a119fe-8e18-7d14-bd2a-4b88b4b79cc6', '{"m2_slots": 2}'::jsonb), -- Mainboard Gigabyte B760M AORUS ELITE AX DDR5 <- OpenDB Motherboard/3bb166d5-a9d4-4dd5-b07d-81176b568a3f.json
('01a119fe-8e18-768f-84ab-cf4b1f272fcb', '{"m2_slots": 2}'::jsonb), -- Mainboard Gigabyte B760M AORUS ELITE X AX DDR5 <- OpenDB Motherboard/27a00b82-f402-4db7-8fbc-37c6321a4d75.json
('01a119fe-8e0d-7afb-9679-487a75e9d29c', '{"m2_slots": 2}'::jsonb), -- Mainboard Gigabyte B760M D2H DDR4 <- OpenDB Motherboard/4c76a2b8-7b81-4809-98c9-efd7b7abce5d.json
('01a119fe-8e1d-7c1b-a45d-91549306ec55', '{"m2_slots": 2}'::jsonb), -- Mainboard Gigabyte B760M DS3H AX DDR4 <- OpenDB Motherboard/20d00588-4011-47ea-a5ae-1d1af0fceb29.json
('01a119fe-8e1b-75ce-8a08-c01acd386af9', '{"m2_slots": 2}'::jsonb), -- Mainboard Gigabyte B760M DS3H DDR4 <- OpenDB Motherboard/63798832-19d3-43e3-9c10-61806081b716.json
('01a119fe-8e18-7e37-b19d-f74012fba5c2', '{"m2_slots": 2}'::jsonb), -- Mainboard Gigabyte B760M DS3H DDR5 <- OpenDB Motherboard/287f7330-1bfa-4b09-a25a-f661f6f0251c.json
('01a119fe-8e18-78b0-8968-7fcb041947ec', '{"m2_slots": 2}'::jsonb), -- Mainboard Gigabyte B760M GAMING DDR4 <- OpenDB Motherboard/50de6a33-7682-44fc-b72d-fbeac2176f18.json
('01a119fe-8e0d-701e-a33b-4a7a93f06559', '{"m2_slots": 2}'::jsonb), -- Mainboard Gigabyte B760M GAMING PLUS WIFI DDR4 <- OpenDB Motherboard/8d587da9-fdba-4f07-a3f9-80a0768fd7b1.json
('01a119fe-8e18-7eb8-a6ae-763c37e4c967', '{"m2_slots": 2}'::jsonb), -- Mainboard Gigabyte B760M GAMING WIFI PLUS DDR5 <- OpenDB Motherboard/a6919550-b1b9-4c22-9042-43af7ae0abeb.json
('01a119fe-8e18-746d-b4ce-c4951bdb0ab2', '{"m2_slots": 2}'::jsonb), -- Mainboard Gigabyte B760M GAMING X DDR4 <- OpenDB Motherboard/7a610909-c79d-4e93-a093-32ed6a29e89b.json
('01a119fe-8e18-7f45-a5be-cb0774558662', '{"m2_slots": 2}'::jsonb), -- Mainboard Gigabyte B760M Gaming X AX DDR4 <- OpenDB Motherboard/2b3b7255-c016-4700-9d39-5dc6916b6a4a.json
('01a119fe-8e13-7e12-a1f7-fc7731ebe174', '{"m2_slots": 2}'::jsonb), -- Mainboard Gigabyte B860M GAMING X WIFI 6E <- OpenDB Motherboard/b12f6ce8-b086-4a74-a186-f78c640bc595.json
('01a119fe-8e1a-7c67-af49-1499bd29c4bd', '{"m2_slots": 1}'::jsonb), -- Mainboard Gigabyte H510M K V2 <- OpenDB Motherboard/e03f1765-eba5-4928-b326-4addd5de8912.json
('01a119fe-8e1a-7faa-bd45-3019d47bc6af', '{"m2_slots": 4}'::jsonb), -- Mainboard Gigabyte X670 GAMING X AX <- OpenDB Motherboard/5a99e451-ab4a-4ced-9a70-cad81e6b1934.json
('01a119fe-8e1a-7ec8-b39f-e763b7248f82', '{"m2_slots": 4}'::jsonb), -- Mainboard Gigabyte X670E AORUS MASTER <- OpenDB Motherboard/cabb5bbf-2d7b-4cfa-b3ea-b88219538f4c.json
('01a119fe-8e1a-7b86-a583-d46e8545dcd5', '{"m2_slots": 3}'::jsonb), -- Mainboard Gigabyte Z690M AORUS ELITE (Intel Z690, Socke <- OpenDB Motherboard/cb7d5d4c-e251-4433-a048-4c25e2bd3aed.json
('01a119fe-8e1d-7316-a8b0-d91044fbe974', '{"m2_slots": 3}'::jsonb), -- Mainboard Gigabyte Z690M AORUS ELITE AX DDR4 <- OpenDB Motherboard/1a565af9-2490-48fc-98b0-ddc4cd76fc2b.json
('01a119fe-8e0c-78de-8134-e2cf059c111a', '{"m2_slots": 2}'::jsonb), -- Mainboard Sapphire NITRO+ B850M WIFI DDR5 <- OpenDB Motherboard/992289fb-9bb9-4c7d-b379-861ae563613f.json
('01a119fe-8df5-7eb6-92df-a62279a82cd3', '{"power_connectors": ["1x16-pin"]}'::jsonb), -- Card màn hình GALAX GeForce RTX 5080 1-Click OC 16GB GD <- OpenDB GPU/249d1368-5c9b-4a3b-8424-7e932517839c.json
('01a119fe-8dde-770a-8331-efb513bd78ec', '{"power_connectors": ["1x16-pin"]}'::jsonb), -- Card màn hình INNO3D GeForce RTX 5080 X3 16GB GDDR7 <- OpenDB GPU/521988e3-484c-495b-b3d0-f224571af1de.json
('01a119fe-8df0-78a7-aeb2-6236e52b1fa6', '{"power_connectors": ["1x16-pin"]}'::jsonb), -- Card màn hình INNO3D GeForce RTX 5080 X3 OC 16GB GDDR7 <- OpenDB GPU/521988e3-484c-495b-b3d0-f224571af1de.json
('01a119fe-8df6-75bd-b798-1257d6d6ce92', '{"power_connectors": ["1x16-pin"]}'::jsonb), -- Card màn hình INNO3D GeForce RTX 5080 X3 OC WHITE 16GB  <- OpenDB GPU/521988e3-484c-495b-b3d0-f224571af1de.json
('01a119fe-8df7-7ddf-91cd-c579fae4ecf1', '{"power_connectors": ["1x16-pin"]}'::jsonb), -- Card màn hình INNO3D GeForce RTX 5090 X3 32GB GDDR7 <- OpenDB GPU/3f90b030-8918-4f03-9587-430110917b23.json
('01a119fe-8def-7593-ac89-ea9051c75237', '{"power_connectors": ["1x16-pin"]}'::jsonb), -- Card màn hình MSI GeForce RTX 5070 12G INSPIRE 3X OC <- OpenDB GPU/89b7b167-eeaa-4c8d-abe9-ee0eb573b80b.json
('01a119fe-8df2-7de1-8681-e0cd980c7f57', '{"power_connectors": ["1x16-pin"]}'::jsonb), -- Card màn hình PALIT GeForce RTX 5070 Gaming Pro 12GB GD <- OpenDB GPU/ece2db6c-8eea-4de0-98f6-6178d7141bcf.json
('01a119fe-8de7-778c-a691-37125df5c5cf', '{"power_connectors": ["1x8-pin"]}'::jsonb), -- Card màn hình PNY GEFORCE RTX 5060 8GB ARGB EPIC-X RGB  <- OpenDB GPU/c4268907-eaf7-44b7-96c2-93b5045c7e43.json
('01a119fe-8df4-73ed-8546-506e0002fd37', '{"power_connectors": ["1x8-pin"]}'::jsonb), -- Card màn hình PNY GeForce RTX 5060 Dual Fan OC 8GB <- OpenDB GPU/c4268907-eaf7-44b7-96c2-93b5045c7e43.json
('01a119fe-8e30-71b7-b1c0-ffede4f4a6f0', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn ASUS TUF Gaming 1200W GOLD PCI GEN 5.0 - 80 Plus  <- OpenDB PSU/3073c2dc-0009-4475-b327-f43c725ebfb4.json
('01a119fe-8e31-75b9-bca0-d314ea5c83a1', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn ASUS TUF Gaming 550B PSU – 550W, 80 Plus Bronze,  <- OpenDB PSU/c8c693dd-a118-438d-9b69-fe0758eac107.json
('01a119fe-8e31-7fa3-8ac0-1ada2f44ebc2', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn ASUS TUF Gaming 650B PSU – 650W, 80 Plus Bronze,  <- OpenDB PSU/0bfedca4-70dc-4b68-a2cc-c262b5b2f767.json
('01a119fe-8e2c-7372-b9ca-14235ba276d1', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn FSP VITA 750BD - 750W (PPA7508005 BRONZE/DÂY LIỀN <- OpenDB PSU/5ae9eafa-7986-4f37-81b3-6b58eea8d771.json
('01a119fe-8e2c-767e-943d-7a5f284d6dd6', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn FSP VITA 850BD -  850W PPA8504502 BRONZE/DÂY LIỀN <- OpenDB PSU/59796799-d966-45f7-83ce-5558c3e384bf.json
('01a119fe-8e2c-7a72-97b0-b30d52a4e691', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn FSP VITA 850GM PPA8504205 GOLD/DÂY RỜI/EU/ĐEN <- OpenDB PSU/57586109-c3e0-482e-abe8-c6af0b6825a8.json
('01a119fe-8e30-71fa-ab6a-9e8b139675a3', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn GIGABYTE GP-UD1000GM PG5 1000W (80 Plus Gold/Full <- OpenDB PSU/492026e0-1dd9-4430-a3f5-4aabfc297c4c.json
('01a119fe-8e29-774d-b3b8-f7a064a2b5d5', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn MSI MAG A750BN PCIE5 750W – 80 Plus Bronze <- OpenDB PSU/a3328835-e0d1-495b-b053-99c1a56b4a0b.json
('01a119fe-8e29-7bed-88fa-026d7124583c', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn Máy Tính ANTEC CUPRUM STRIKE CSK650 (650w, 80 Plu <- OpenDB PSU/4c9099ba-c801-4255-876f-1bcb6fc45c64.json
('01a119fe-8e30-7783-a9c5-01f128743ab3', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn Máy Tính MSI MAG A550BN 550W - 80 Plus Bronze <- OpenDB PSU/5a1668b7-4339-4473-b693-560801373594.json
('01a119fe-8e30-73fd-ac27-81428146640d', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn Máy Tính MSI MAG A650BN 650W - 80 Plus Bronze <- OpenDB PSU/c567736b-49b3-47c5-b355-22d7d11e5783.json
('01a119fe-8e2f-778c-addf-33eb39c7a2f0', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn Máy Tính MSI MPG A850G PCIE 5.0 (850W, 80 PLUS GO <- OpenDB PSU/ff70636b-cd62-4035-9d51-b7fccec4926b.json
('01a119fe-8e29-7f30-ac44-a3a06bc92cb9', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn Super Flower Leadex Platinum 1600W SF-1600F14HP <- OpenDB PSU/c96b47de-aeb3-44c5-a7e0-1ce7fdb28b69.json
('01a119fe-8e2d-7c13-af71-f15fa831b943', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn máy tính Antec NeoECO NE1000G M ATX 3.0 1000W (Fu <- OpenDB PSU/66e1d4a3-b729-4be3-9c69-eaec1a54b909.json
('01a119fe-8e2f-78ae-9113-53f6f6a3dc56', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn máy tính Antec NeoECO NE1300G M ATX 3.0 1300W (Fu <- OpenDB PSU/7b226832-a476-47c7-be14-fd69485f1622.json
('01a119fe-8e2e-7115-83fb-cf9cd776ee7e', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn máy tính Corsair RM1000x Shift White 1000W 80 Plu <- OpenDB PSU/2e5579f2-9ebe-4d34-bd8d-deb471c1f2a6.json
('01a119fe-8e2b-7342-867b-f40e98f12040', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn máy tính Corsair RM850e ATX 3.1 Cybenetics Gold - <- OpenDB PSU/3cb3a850-2b1f-4b75-b205-959244486164.json
('01a119fe-8e31-7de8-98b1-8c7e57719728', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn máy tính GIGABYTE GP-P550B- 550W (80 PLus Bronze/ <- OpenDB PSU/ac2f5f47-1ea4-4909-8b72-ae3fe5b6109e.json
('01a119fe-8e2a-7ffe-aa94-ae1b33eb8e88', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn máy tính Super Flower LEADEX VII Platinum PRO 120 <- OpenDB PSU/a45b300e-6d5a-43f4-969e-3fa43239a40d.json
('01a119fe-8e2a-7303-be0f-971c518c23b8', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn máy tính Super Flower LEADEX VII Platinum PRO 120 <- OpenDB PSU/a7c84ddb-50fe-47bc-97a8-19f73a624963.json
('01a119fe-8e2a-7e1b-a916-387874813787', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn máy tính Super Flower LEADEX VII XG 1000W ATX3.1  <- OpenDB PSU/8adfbef3-4f40-40cc-88d4-50ff58684f03.json
('01a119fe-8e2a-7f5e-91d4-68607a184eb1', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn máy tính Super Flower LEADEX VII XG 1000W ATX3.1  <- OpenDB PSU/420247eb-ba07-4025-b0d3-e3a5b87bd14b.json
('01a119fe-8e2a-7c8a-8a64-87f188902e56', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn máy tính Super Flower LEADEX VII XG 850W ATX3.1 8 <- OpenDB PSU/317b18c2-3d64-4a7d-b891-f8cb11f5349b.json
('01a119fe-8e2a-7256-886c-4d0d3b192864', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn máy tính Super Flower Leadex III Gold 850W ATX 3. <- OpenDB PSU/679b1514-3d77-440a-9450-e5e5c76c59e8.json
('01a119fe-8e29-7565-a0b9-d019aad40aee', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn máy tính SuperFlower LEADEX  2800W ATX 3.1| Cyben <- OpenDB PSU/937dd5fa-0fb8-4429-84f2-4f4f15245e48.json
('01a119fe-8e29-7661-9ba6-2ddbdb5e7221', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn máy tính SuperFlower Leadex VII XG 1300W ATX3.1 8 <- OpenDB PSU/2650b17e-9bb7-4967-b5cf-8633ef944100.json
('01a119fe-8e2a-7bce-aaf9-b5f93dda4483', '{"psu_form_factor": "ATX"}'::jsonb), -- Nguồn máy tính SuperFlower ZILLION FG GOLD 850W ATX3.1  <- OpenDB PSU/cff0dea1-c7dd-46a9-90c9-0b645343d396.json
('01a119fe-8e30-7c9b-af01-2aa49c50177d', '{"psu_form_factor": "SFX-L"}'::jsonb), -- Nguồn SFX-L ASUS ROG LOKI 1000P 1000W PLATINUM ( PCI GE <- product name
('01a119fe-8e2f-72a3-9d65-c446883045d1', '{"psu_form_factor": "SFX"}'::jsonb), -- Nguồn máy tính Corsair SF750 750W (80 Plus Platinum - S <- product name
('01a119fe-8e2a-7e86-847f-babd857a00dc', '{"psu_form_factor": "SFX"}'::jsonb), -- Nguồn máy tính SuperFlower ZILLION SFX 750W ATX 3.1 80  <- product name
('01a119fe-8e2a-7f0a-9daa-4dc809d64ba8', '{"psu_form_factor": "SFX"}'::jsonb), -- Nguồn máy tính SuperFlower ZILLION SFX 850W ATX 3.1 80  <- product name
('01a119fe-8e2a-749d-8ee6-67901bc21a62', '{"psu_form_factor": "SFX"}'::jsonb), -- Nguồn máy tính SuperFlower ZILLION SFX 850W ATX 3.1 WHI <- product name
('01a119fe-8e49-77c2-982f-228cae7287d5', '{"psu_included": true}'::jsonb), -- Vỏ case InWin A1 Plus Black QI Charger - Full Side Temp <- OpenDB
('01a119fe-8e49-7270-82dd-748dcfacadda', '{"psu_included": true}'::jsonb), -- Vỏ case InWin A1 Plus Pink QI Charger - Full Side Tempe <- OpenDB
('01a119fe-8e49-7720-9b17-e739f574b8b0', '{"psu_included": true}'::jsonb), -- Vỏ case InWin A1 Plus White QI Charger - Full Side Temp <- OpenDB
('01a119fe-8e3c-7fd7-94f7-a46b99d9b1ac', '{"psu_included": true}'::jsonb), -- Vỏ Case Cooler Master SHARK X - White (Phiên bản giới h <- product name
('01a119fe-8e41-73db-a955-0ae2507a8ea2', '{"psu_included": true}'::jsonb), -- Vỏ Case Inwin A1 Prime Black ( Mini Tower / Màu Đen/ Gắ <- product name
('01a119fe-8e41-776c-b5e2-57e745a8a801', '{"psu_included": true}'::jsonb), -- Vỏ Case Inwin A1 Prime White ( Mini Tower / Màu Trắng/  <- product name
('01a119fe-8e48-7ea7-a632-1e9d081ac414', '{"psu_included": true}'::jsonb), -- Vỏ case NZXT H1 (Mini Tower/Màu Trắng Đen) <- https://nzxt.com/blogs/news/nzxt-announces-the-h1-small-form-factor-mini-itx-case-and-nzxt-bld-h1-mini-pc?market=us
('01a119fe-8e48-7ac9-9cf2-cd721e7b9605', '{"psu_included": true}'::jsonb), -- Vỏ case NZXT H1 (Mini Tower/Màu Đen) <- https://nzxt.com/blogs/news/nzxt-announces-the-h1-small-form-factor-mini-itx-case-and-nzxt-bld-h1-mini-pc?market=us
('01a119fe-8e3d-7acb-8bf1-431dd5de3ad2', '{"supported_psu_form_factors": ["ATX"]}'::jsonb), -- VỎ CASE MONTECH KING 95 BLACK (ATX/MID TOWER/MÀU ĐEN) <- OpenDB PCCase/a781839e-6ec2-412d-9e4d-285a73233eae.json
('01a119fe-8e3d-70b6-bbcf-d0cf59172a30', '{"supported_psu_form_factors": ["ATX"]}'::jsonb), -- VỎ CASE MONTECH KING 95 PRO BLACK (ATX/MID TOWER/MÀU ĐE <- OpenDB PCCase/2a1d4019-0f7d-4daf-b8e3-ff8735e3718d.json
('01a119fe-8e3d-7dfa-9ce8-050b37af8e2e', '{"supported_psu_form_factors": ["ATX"]}'::jsonb), -- VỎ CASE MONTECH KING 95 PRO RED (ATX/MID TOWER/MÀU ĐỎ/6 <- OpenDB PCCase/8f8bdada-1775-48f3-bb96-7e80c78e1771.json
('01a119fe-8e3d-73b3-b2b1-f57164ee8be1', '{"supported_psu_form_factors": ["ATX"]}'::jsonb), -- VỎ CASE MONTECH KING 95 PRO WHITE (ATX/MID TOWER/MÀU TR <- OpenDB PCCase/271ac65d-6af5-4159-a76e-b5e8fc9d38a3.json
('01a119fe-8e3d-7aa8-b68b-29dabbaf4d9a', '{"supported_psu_form_factors": ["ATX"]}'::jsonb), -- VỎ CASE MONTECH KING 95 RED (ATX/MID TOWER/MÀU ĐỎ) <- OpenDB PCCase/cc9f88cb-9baf-4ff8-b527-c1221bb9106b.json
('01a119fe-8e3d-74b6-b9be-5d4b4a6f4a26', '{"supported_psu_form_factors": ["ATX"]}'::jsonb), -- VỎ CASE MONTECH KING 95 WHITE (ATX/MID TOWER/MÀU TRẮNG) <- OpenDB PCCase/9736cc65-b1fe-4421-a00b-df723569e618.json
('01a119fe-8e42-7742-9931-44fd12f48342', '{"supported_psu_form_factors": ["ATX"]}'::jsonb), -- Vỏ Case Asus AP201 Asus Prime CASE TG Black (Mini Tower <- OpenDB PCCase/6224e208-9084-4369-9f23-dc1d2b5c6a52.json
('01a119fe-8e42-7ba3-aedb-904f9dc5adec', '{"supported_psu_form_factors": ["ATX"]}'::jsonb), -- Vỏ Case Asus AP201 Asus Prime CASE TG White (Mini Tower <- OpenDB PCCase/6085f441-2482-4d31-bce6-031c683805cb.json
('01a119fe-8e34-74f4-b494-81f02f1ea576', '{"supported_psu_form_factors": ["ATX"]}'::jsonb), -- Vỏ Case Asus ROG GR20 Edition 20 (Mid Tower/ Màu Đen) <- OpenDB PCCase/e1732c54-d785-435d-8cc4-02f90ef8351d.json
('01a119fe-8e37-7515-be23-4bd292b9f3e0', '{"supported_psu_form_factors": ["ATX"]}'::jsonb), -- Vỏ Case Asus ROG Strix Helios II Hatsune Miku Edition <- OpenDB PCCase/f908a999-f62d-454b-8c61-09bc55be2129.json
('01a119fe-8e3f-7a5e-a4ee-00271d128c39', '{"supported_psu_form_factors": ["ATX"]}'::jsonb), -- Vỏ Case Corsair 5000D Airflow TG Black <- OpenDB PCCase/72300f8f-b1d1-4374-b3ff-d5c075d9b3fd.json
('01a119fe-8e38-7ff9-a8bc-3a398dd7cbaf', '{"supported_psu_form_factors": ["ATX"]}'::jsonb), -- Vỏ Case Darkflash Floatron F1 Black (M-ATX / Màu Đen) <- OpenDB PCCase/2fdafb20-cc9e-4796-a43b-f323d081cd6a.json
('01a119fe-8e36-7b37-b453-eb5df88ed155', '{"supported_psu_form_factors": ["ATX"]}'::jsonb), -- Vỏ Case Lian Li O11 Vision M Black <- OpenDB PCCase/239bbf73-b1e0-4450-b5c1-6d5d13e7cc04.json
('01a119fe-8e36-7511-a282-03ef3bea89c7', '{"supported_psu_form_factors": ["ATX"]}'::jsonb), -- Vỏ Case Lian Li O11 Vision M White <- OpenDB PCCase/239bbf73-b1e0-4450-b5c1-6d5d13e7cc04.json
('01a119fe-8e3d-708d-9eb8-82336ab52c25', '{"supported_psu_form_factors": ["ATX"]}'::jsonb), -- Vỏ Case Montech KING 95 PRO Blue ARGB (ATX/MID TOWER/MÀ <- OpenDB PCCase/edca3c8f-4af2-4dfe-b864-f41f9cbcfc46.json
('01a119fe-8e36-77a4-860c-0393bd097cb1', '{"supported_psu_form_factors": ["ATX"]}'::jsonb), -- CASE MÁY TÍNH GAMDIAS ATHENA M4M BLACK ARGB <- https://www.jbhifi.com.au/products/gamdias-athena-m4m-m-atx-pc-case-tempered-glass-with-3-built-in-pwm-fans
('01a119fe-8e44-768e-8347-010b45da2b9c', '{"supported_psu_form_factors": ["SFX", "SFX-L"]}'::jsonb), -- Vỏ case Cooler Master MasterBox NR200 Black (Mini ITX  <- https://www.coolermaster.com/en-global/products/masterbox-nr200.html
('01a119fe-8e44-7228-8485-9200f264d7b3', '{"supported_psu_form_factors": ["SFX", "SFX-L"]}'::jsonb), -- Vỏ case Cooler Master MasterBox NR200 White (Mini ITX  <- https://www.coolermaster.com/en-global/products/masterbox-nr200.html
('01a119fe-8e45-7193-b86a-96ca60f0e479', '{"supported_psu_form_factors": ["SFX", "SFX-L"]}'::jsonb), -- Vỏ case Cooler Master MasterBox NR200P Black (Mini ITX <- https://www.coolermaster.com/en-global/products/masterbox-nr200p.html
('01a119fe-8e45-7452-a23b-150dd725aa81', '{"supported_psu_form_factors": ["SFX", "SFX-L"]}'::jsonb), -- Vỏ case Cooler Master MasterBox NR200P White (Mini ITX <- https://www.coolermaster.com/en-global/products/masterbox-nr200p.html
('01a119fe-8e34-7034-bf48-fe846892c43a', '{"supported_psu_form_factors": ["ATX"]}'::jsonb), -- Vỏ Case Gamdias ATLAS M4 - 4 FAN ARGB (Mid Tower/ Màu Đ <- https://www.tweaktown.com/reviews/11660/gamdias-atlas-m4-mid-tower-chassis/index.html
('01a119fe-8e3f-7216-b6fe-e1e4e6d1d508', '{"supported_psu_form_factors": ["SFX", "SFX-L"]}'::jsonb), -- Vỏ Case Lian-Li A4 H2O Black <- https://lian-li.com/product/a4h2o/
('01a119fe-8e47-7ca9-a076-2d4bc4b754ce', '{"supported_psu_form_factors": ["ATX", "SFX"]}'::jsonb), -- Vỏ Case NZXT H210 (Mini Tower/Màu Trắng) <- https://nzxt.com/product/h210
('01a119fe-8e47-7844-997a-343be94557a8', '{"supported_psu_form_factors": ["ATX", "SFX"]}'::jsonb), -- Vỏ Case NZXT H210 (Mini Tower/Màu Đen) <- https://nzxt.com/product/h210
('01a119fe-8e38-7c26-ae6a-0e1bb564a322', '{"supported_psu_form_factors": ["ATX", "SFX"]}'::jsonb), -- Vỏ Case máy tính DeepCool CH160 PLUS Black <- https://deepcool.com/products/Cases/CH160-PLUS-Portable-M-ATX-Compact-Case/2025/21475.shtml
('01a119fe-8e38-737b-bfe9-f7744b220ab4', '{"supported_psu_form_factors": ["ATX", "SFX"]}'::jsonb), -- Vỏ Case máy tính DeepCool CH160 PLUS WHITE <- https://deepcool.com/products/Cases/CH160-PLUS-Portable-M-ATX-Compact-Case/2025/21475.shtml
('01a119fe-8e48-7eaf-a743-f2d016f94df8', '{"supported_psu_form_factors": ["ATX", "SFX"]}'::jsonb); -- Vỏ case Asus ROG Z11 ITX (Mini ITX Tower/Màu đen) <- https://rog.asus.com/cases/rog-z11-model/spec
