-- PC builds of signed-in customers. Every proposal, edit or restore adds a version; a version never changes afterwards,
-- so an older one can always be looked at, compared or restored.
CREATE TABLE pc_builds (
    id              UUID PRIMARY KEY DEFAULT uuidv7(),
    customer_id     UUID NOT NULL, -- ref -> Identity Service (accounts.id), no cross-DB FK
    creation_key    UUID NOT NULL, -- idempotency key of the request that created the build
    last_version_no INT NOT NULL DEFAULT 0 CHECK (last_version_no >= 0),
    saved_at        TIMESTAMPTZ, -- set once the customer keeps the build; until then it is deleted 30 days after its last change
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uk_pc_builds_customer_key UNIQUE (customer_id, creation_key)
);
CREATE INDEX idx_pc_builds_unsaved ON pc_builds(updated_at) WHERE saved_at IS NULL;

CREATE TABLE pc_build_versions (
    id                UUID PRIMARY KEY DEFAULT uuidv7(),
    build_id          UUID NOT NULL REFERENCES pc_builds(id) ON DELETE CASCADE,
    version_no        INT NOT NULL CHECK (version_no > 0),
    idempotency_key   UUID NOT NULL, -- shared by the versions one request created
    parent_version_id UUID REFERENCES pc_build_versions(id), -- the version this one was made from
    origin            VARCHAR(10) NOT NULL CHECK (origin IN ('SUGGESTED', 'EDITED', 'RESTORED')),
    kind              VARCHAR(20) CHECK (kind IN ('RECOMMENDED', 'CHEAPER', 'OTHER_NEED', 'NEWER_PLATFORM')),
    wishes            JSONB NOT NULL, -- what the customer asked for: budget, needs, chosen and owned parts
    notes             JSONB, -- what the proposal could not serve
    total_price       BIGINT NOT NULL CHECK (total_price >= 0),
    score             NUMERIC(4, 1),
    verdict           VARCHAR(20) NOT NULL CHECK (verdict IN ('VERIFIED', 'NEEDS_CHECK')),
    compatibility     JSONB NOT NULL, -- result of every rule, with the version of the rule set
    created_at        TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT uk_pc_build_versions_no UNIQUE (build_id, version_no),
    CONSTRAINT ck_pc_build_versions_kind CHECK ((origin = 'SUGGESTED') = (kind IS NOT NULL))
);
-- Deleting a build looks for the children of each of its versions
CREATE INDEX idx_pc_build_versions_parent ON pc_build_versions(parent_version_id);

CREATE TABLE pc_build_items (
    id             UUID PRIMARY KEY DEFAULT uuidv7(),
    version_id     UUID NOT NULL REFERENCES pc_build_versions(id) ON DELETE CASCADE,
    slot           VARCHAR(20) NOT NULL,
    -- NULL for a part the customer owns that the shop does not sell. No FK: history must not keep a product from being deleted.
    variant_id     UUID,
    product_id     UUID,
    name           VARCHAR(500) NOT NULL,
    specifications JSONB NOT NULL,
    quantity       INT NOT NULL CHECK (quantity > 0),
    unit_price     BIGINT NOT NULL CHECK (unit_price >= 0),
    part_use       VARCHAR(10) NOT NULL CHECK (part_use IN ('OPTIONAL', 'CHOSEN', 'OWNED')),
    CONSTRAINT uk_pc_build_items_slot UNIQUE (version_id, slot)
);
