-- Wiremit transfers service: database schema (PostgreSQL)

CREATE TABLE customers (
    id          BIGSERIAL PRIMARY KEY,
    full_name   TEXT        NOT NULL,
    email       TEXT        NOT NULL UNIQUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE recipients (
    id             BIGSERIAL PRIMARY KEY,
    customer_id    BIGINT      NOT NULL REFERENCES customers (id),
    full_name      TEXT        NOT NULL,
    account_number TEXT        NOT NULL,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    -- lets transfers prove a recipient belongs to a specific customer
    UNIQUE (id, customer_id)
);

CREATE TABLE transfers (
    id           BIGSERIAL PRIMARY KEY,
    customer_id  BIGINT         NOT NULL REFERENCES customers (id),
    recipient_id BIGINT         NOT NULL,
    amount       NUMERIC(12, 2) NOT NULL CHECK (amount BETWEEN 10 AND 1000),
    fee          NUMERIC(12, 2) NOT NULL CHECK (fee >= 2),
    total        NUMERIC(12, 2) NOT NULL,
    status       TEXT           NOT NULL DEFAULT 'PENDING'
                 CHECK (status IN ('PENDING', 'PAID', 'FAILED', 'CANCELLED')),
    created_at   TIMESTAMPTZ    NOT NULL DEFAULT now(),
    CHECK (total = amount + fee),
    -- recipient must belong to the SAME customer as the transfer
    FOREIGN KEY (recipient_id, customer_id)
        REFERENCES recipients (id, customer_id)
);

CREATE INDEX idx_transfers_customer_created ON transfers (customer_id, created_at DESC);
CREATE INDEX idx_transfers_status_created   ON transfers (status, created_at);