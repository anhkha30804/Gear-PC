-- Data for fix-ssd-prices.*.sql (included with \ir): 2 wrong prices in VND, with the old and the new value. Do not run on its own.
-- The new prices are the owner's decision of 2026-12-25; each line names the shop page they follow after "<-".
CREATE TEMP TABLE ssd_price_fix (variant_id uuid PRIMARY KEY, old_price bigint NOT NULL, new_price bigint NOT NULL)
    ON COMMIT PRESERVE ROWS;
INSERT INTO ssd_price_fix (variant_id, old_price, new_price) VALUES
('01a119fe-8e25-70ec-ad27-ceb22627034b', 2590000, 12500000), -- Samsung 980 PRO 2TB <- https://minhancomputer.com/o-cung-ssd-samsung-980-pro-2tb.html
('01a119fe-8e24-7b8e-b818-490f0d14d867', 5290000, 49990000); -- Samsung 9100 Pro 4TB <- https://www.phucanh.vn/o-ssd-samsung-9100-pro-mz-vap4t0bw-4tb.html
