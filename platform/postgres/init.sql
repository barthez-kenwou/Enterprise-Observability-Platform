-- =============================================================================
-- Seed schema for the "product-service" demo application.
-- Mounted into the official postgres image's /docker-entrypoint-initdb.d/,
-- so it runs automatically exactly once, on first container startup.
-- =============================================================================

CREATE TABLE IF NOT EXISTS products (
    id          SERIAL PRIMARY KEY,
    name        TEXT NOT NULL,
    description TEXT NOT NULL,
    price_cents INTEGER NOT NULL,
    currency    TEXT NOT NULL DEFAULT 'XAF',
    stock       INTEGER NOT NULL DEFAULT 0,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

INSERT INTO products (name, description, price_cents, currency, stock) VALUES
    ('Mechanical Keyboard',   'Hot-swappable 75% mechanical keyboard',        4500000, 'XAF', 42),
    ('Noise-Cancelling Headset', 'Over-ear ANC headset with 30h battery',     6900000, 'XAF', 17),
    ('27" 4K Monitor',        'IPS panel, 4K UHD, USB-C 90W',                 18900000, 'XAF', 9),
    ('Ergonomic Chair',       'Mesh back, adjustable lumbar support',         25000000, 'XAF', 5),
    ('USB-C Docking Station', '10-in-1 hub with dual HDMI and 100W PD',       3200000, 'XAF', 63),
    ('Standing Desk',         'Electric height-adjustable desk, 140x70cm',    35000000, 'XAF', 3),
    ('Webcam 1080p',          'Autofocus webcam with privacy shutter',        2100000, 'XAF', 120),
    ('Portable SSD 1TB',      'USB 3.2 Gen 2, up to 1050MB/s',                4800000, 'XAF', 55)
ON CONFLICT DO NOTHING;

-- Used by postgres_exporter's pg_stat_statements-based queries in Phase 2+
-- (slow query analysis). Safe to create even if unused in Phase 1.
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;
