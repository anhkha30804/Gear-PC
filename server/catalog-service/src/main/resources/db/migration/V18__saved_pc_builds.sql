-- Which version of a build the customer keeps, and what they call it. saved_at (V17) was never written before.
ALTER TABLE pc_builds ADD COLUMN saved_version_id UUID REFERENCES pc_build_versions(id);
ALTER TABLE pc_builds ADD COLUMN name VARCHAR(100);
ALTER TABLE pc_builds ADD CONSTRAINT ck_pc_builds_saved CHECK ((saved_at IS NULL) = (saved_version_id IS NULL));
CREATE INDEX idx_pc_builds_saved ON pc_builds(customer_id, saved_at DESC) WHERE saved_at IS NOT NULL;
