-- One row per confirmed "add these to my cart". The same key sent again adds nothing.
CREATE TABLE cart_additions (
    customer_id     UUID NOT NULL, -- ref -> Identity Service (customers.account_id), no cross-DB FK
    idempotency_key UUID NOT NULL,
    created_at      TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (customer_id, idempotency_key)
);
