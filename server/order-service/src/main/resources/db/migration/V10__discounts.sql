-- The discounts of the former promotion-service, as its database had them after its last migration.
-- scripts/copy-discounts-to-order-db.sh brings over the rows of an existing promotion_db.
CREATE TABLE discounts (
    id                  UUID PRIMARY KEY DEFAULT uuidv7(),
    code                VARCHAR(50),
    title               VARCHAR(255) NOT NULL,
    discount_type       VARCHAR(10) NOT NULL CHECK (discount_type IN ('PERCENT', 'FIXED')),
    value               INT NOT NULL,
    application_scope   VARCHAR(20) NOT NULL CHECK (application_scope IN ('ORDER', 'ALL_ITEMS', 'CATEGORY')),
    min_order_amount    BIGINT NOT NULL DEFAULT 0 CHECK (min_order_amount >= 0),
    start_at            TIMESTAMPTZ NOT NULL,
    end_at              TIMESTAMPTZ NOT NULL,
    description         TEXT,
    created_by          UUID, -- ref -> Identity Service (employees.account_id), no cross-DB FK
    updated_by          UUID, -- ref -> Identity Service (employees.account_id), no cross-DB FK
    created_at          TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at          TIMESTAMPTZ,
    status              VARCHAR(20) NOT NULL DEFAULT 'ACTIVE' CHECK (status IN ('ACTIVE', 'INACTIVE', 'DELETED')),
    CHECK (start_at < end_at),
    CHECK (
        (discount_type = 'PERCENT' AND value BETWEEN 1 AND 100)
        OR (discount_type = 'FIXED' AND value > 0)
    )
);

-- A code is unique only among non-deleted discounts, so a deleted discount's code can be reused.
CREATE UNIQUE INDEX discounts_normalized_code ON discounts (upper(code)) WHERE code IS NOT NULL AND status <> 'DELETED';

CREATE TABLE discount_categories (
    discount_id UUID NOT NULL REFERENCES discounts(id),
    category_id UUID NOT NULL, -- ref -> Catalog Service (categories.id), no cross-DB FK
    PRIMARY KEY (discount_id, category_id)
);

CREATE INDEX idx_discount_categories_category_id ON discount_categories(category_id);

-- ORDER and ALL_ITEMS discounts have no targets, a CATEGORY discount has at least one. The triggers are deferred, so that
-- a discount and its targets can be written in one transaction; only the discount touched by the changed row is checked.
CREATE FUNCTION enforce_discount_scope_targets()
RETURNS TRIGGER AS $$
DECLARE
    target_discount_id  UUID;
    invalid_discount_id UUID;
BEGIN
    IF TG_TABLE_NAME = 'discounts' THEN
        target_discount_id := NEW.id;
    ELSIF TG_OP = 'DELETE' THEN
        target_discount_id := OLD.discount_id;
    ELSE
        target_discount_id := NEW.discount_id;
    END IF;

    SELECT d.id
    INTO invalid_discount_id
    FROM discounts d
    WHERE d.id = target_discount_id
      AND (
            (
                d.application_scope IN ('ORDER', 'ALL_ITEMS')
                AND EXISTS (SELECT 1 FROM discount_categories dc WHERE dc.discount_id = d.id)
            )
            OR (
                d.application_scope = 'CATEGORY'
                AND NOT EXISTS (SELECT 1 FROM discount_categories dc WHERE dc.discount_id = d.id)
            )
      );

    IF invalid_discount_id IS NOT NULL THEN
        RAISE EXCEPTION 'Discount % has targets inconsistent with application_scope', invalid_discount_id;
    END IF;
    RETURN NULL;
END;
$$ LANGUAGE plpgsql;

CREATE CONSTRAINT TRIGGER trg_discount_scope_targets
    AFTER INSERT OR UPDATE ON discounts
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION enforce_discount_scope_targets();

CREATE CONSTRAINT TRIGGER trg_discount_category_targets
    AFTER INSERT OR UPDATE OR DELETE ON discount_categories
    DEFERRABLE INITIALLY DEFERRED
    FOR EACH ROW EXECUTE FUNCTION enforce_discount_scope_targets();
