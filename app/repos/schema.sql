-- 众得云田 · 新农人智营台 —— 业务库 schema（SQLite）
-- 金额一律整数分；JSON 字段以 TEXT 存储，由应用层负责序列化。
-- 真实性三分法：reality ∈ (real, derived, simulated)

PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS region (
    code        TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    level       INTEGER NOT NULL CHECK (level BETWEEN 1 AND 4),
    parent_code TEXT REFERENCES region(code)
);

CREATE TABLE IF NOT EXISTS new_farmer (
    id           TEXT PRIMARY KEY,
    name         TEXT NOT NULL,
    phone_masked TEXT NOT NULL,
    village_code TEXT NOT NULL REFERENCES region(code),
    level        INTEGER NOT NULL DEFAULT 1,
    status       TEXT NOT NULL DEFAULT 'active',
    created_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS crop_variety (
    id               TEXT PRIMARY KEY,
    name             TEXT NOT NULL,
    category         TEXT NOT NULL,
    cycle_days       INTEGER NOT NULL,
    gdd_required     REAL NOT NULL,
    grade_rules_json TEXT NOT NULL DEFAULT '{}',
    point_rules_json TEXT NOT NULL DEFAULT '[]',
    reality          TEXT NOT NULL DEFAULT 'real'
);

CREATE TABLE IF NOT EXISTS farm (
    id          TEXT PRIMARY KEY,
    farmer_id   TEXT NOT NULL REFERENCES new_farmer(id),
    name        TEXT NOT NULL,
    region_code TEXT NOT NULL REFERENCES region(code),
    lng         REAL NOT NULL,
    lat         REAL NOT NULL,
    total_mu    REAL NOT NULL CHECK (total_mu > 0),
    intro       TEXT,
    template_id TEXT,
    site_status TEXT NOT NULL DEFAULT 'draft',
status        TEXT NOT NULL DEFAULT 'draft',
    idem_key      TEXT,
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS plot (
    id                   TEXT PRIMARY KEY,
    farm_id              TEXT NOT NULL REFERENCES farm(id),
    name                 TEXT NOT NULL,
    crop_variety_id      TEXT NOT NULL REFERENCES crop_variety(id),
    area_mu              REAL NOT NULL CHECK (area_mu > 0),
    lng                  REAL NOT NULL,
    lat                  REAL NOT NULL,
    plant_date           TEXT,
    expected_harvest_date TEXT
);

CREATE TABLE IF NOT EXISTS batch (
    id              TEXT PRIMARY KEY,
    plot_id         TEXT NOT NULL REFERENCES plot(id),
    batch_no        TEXT NOT NULL UNIQUE,
    sow_date        TEXT NOT NULL,
    harvest_date    TEXT,
    est_yield_kg    REAL NOT NULL DEFAULT 0,
    actual_yield_kg REAL,
    grade           TEXT,
    status          TEXT NOT NULL DEFAULT 'planned',
    reality         TEXT NOT NULL DEFAULT 'derived'
);

CREATE TABLE IF NOT EXISTS monitor_daily (
    id          TEXT PRIMARY KEY,
    plot_id     TEXT NOT NULL REFERENCES plot(id),
    obs_date    TEXT NOT NULL,
    temp_avg_c  REAL NOT NULL,
    temp_max_c  REAL NOT NULL,
    temp_min_c  REAL NOT NULL,
    precip_mm   REAL,
    solar_mj    REAL,
    gdd         REAL NOT NULL,
    soil_ph     REAL,
    soil_oc     REAL,
    reality     TEXT NOT NULL DEFAULT 'real',
    UNIQUE (plot_id, obs_date)
);

CREATE TABLE IF NOT EXISTS supply_sku (
    id              TEXT PRIMARY KEY,
    name            TEXT NOT NULL,
    category        TEXT NOT NULL,
    spec            TEXT NOT NULL,
    unit            TEXT NOT NULL,
    origin_region   TEXT NOT NULL,
    base_price_cent INTEGER NOT NULL CHECK (base_price_cent >= 0),
    grade_std       TEXT NOT NULL,
    shelf_life_days INTEGER NOT NULL,
    cold_chain      INTEGER NOT NULL DEFAULT 0,
    reality         TEXT NOT NULL DEFAULT 'real'
);

CREATE TABLE IF NOT EXISTS listing (
    id            TEXT PRIMARY KEY,
    farm_id       TEXT NOT NULL REFERENCES farm(id),
    batch_id      TEXT NOT NULL REFERENCES batch(id),
    supply_sku_id TEXT NOT NULL REFERENCES supply_sku(id),
    title         TEXT NOT NULL,
    price_cent    INTEGER NOT NULL CHECK (price_cent >= 0),
    stock         INTEGER NOT NULL DEFAULT 0 CHECK (stock >= 0),
    status        TEXT NOT NULL DEFAULT 'draft',
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS content_asset (
    id            TEXT PRIMARY KEY,
    farm_id       TEXT REFERENCES farm(id),
    listing_id    TEXT REFERENCES listing(id),
    type          TEXT NOT NULL,
    body_json     TEXT NOT NULL DEFAULT '{}',
    slot_refs_json TEXT NOT NULL DEFAULT '{}',
    ai_trace_id   TEXT,
    status        TEXT NOT NULL DEFAULT 'draft',
    created_at    TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS "order" (
    id           TEXT PRIMARY KEY,
    listing_id   TEXT NOT NULL REFERENCES listing(id),
    buyer_masked TEXT NOT NULL,
    qty          INTEGER NOT NULL CHECK (qty > 0),
    amount_cent  INTEGER NOT NULL CHECK (amount_cent >= 0),
    status       TEXT NOT NULL DEFAULT 'created',
    promised_at  TEXT NOT NULL,
    created_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS fulfillment (
    id           TEXT PRIMARY KEY,
    order_id     TEXT NOT NULL REFERENCES "order"(id),
    warehouse    TEXT NOT NULL,
    carrier      TEXT,
    pick_at      TEXT,
    ship_at      TEXT,
    arrive_at    TEXT,
    delay_reason TEXT NOT NULL DEFAULT 'none',
    status       TEXT NOT NULL DEFAULT 'pending'
);

CREATE TABLE IF NOT EXISTS qc_event (
    id          TEXT PRIMARY KEY,
    batch_id    TEXT REFERENCES batch(id),
    order_id    TEXT REFERENCES "order"(id),
    type        TEXT NOT NULL,
    item        TEXT NOT NULL,
    value       REAL NOT NULL,
    std         TEXT NOT NULL,
    grade       TEXT,
    conclusion  TEXT,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS trace_code (
    code            TEXT PRIMARY KEY,
    batch_id        TEXT NOT NULL REFERENCES batch(id),
    qc_ids_json     TEXT NOT NULL DEFAULT '[]',
    fulfillment_id  TEXT REFERENCES fulfillment(id),
    verify_count    INTEGER NOT NULL DEFAULT 0,
    created_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS task (
    id          TEXT PRIMARY KEY,
    farmer_id   TEXT NOT NULL REFERENCES new_farmer(id),
    biz_date    TEXT NOT NULL,
    type        TEXT NOT NULL,
    priority    REAL NOT NULL,
    title       TEXT NOT NULL,
    reason_json TEXT NOT NULL DEFAULT '{}',
    status      TEXT NOT NULL DEFAULT 'open',
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS decision_log (
    id           TEXT PRIMARY KEY,
    trace_id     TEXT NOT NULL,
    actor        TEXT NOT NULL,
    intent       TEXT NOT NULL,
    inputs_json  TEXT NOT NULL DEFAULT '{}',
    outputs_json TEXT NOT NULL DEFAULT '{}',
    model        TEXT,
    prompt_hash  TEXT,
    validation   TEXT NOT NULL DEFAULT 'skipped',
    created_at   TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_plot_farm ON plot(farm_id);
CREATE INDEX IF NOT EXISTS idx_batch_plot ON batch(plot_id);
CREATE INDEX IF NOT EXISTS idx_monitor_plot_date ON monitor_daily(plot_id, obs_date);
CREATE INDEX IF NOT EXISTS idx_listing_farm ON listing(farm_id);
CREATE INDEX IF NOT EXISTS idx_listing_batch ON listing(batch_id);
CREATE INDEX IF NOT EXISTS idx_content_listing ON content_asset(listing_id);
CREATE INDEX IF NOT EXISTS idx_order_listing ON "order"(listing_id);
CREATE INDEX IF NOT EXISTS idx_fulfillment_order ON fulfillment(order_id);
CREATE INDEX IF NOT EXISTS idx_qc_batch ON qc_event(batch_id);
CREATE INDEX IF NOT EXISTS idx_qc_order ON qc_event(order_id);
CREATE INDEX IF NOT EXISTS idx_task_farmer_date ON task(farmer_id, biz_date);
CREATE INDEX IF NOT EXISTS idx_log_trace ON decision_log(trace_id);