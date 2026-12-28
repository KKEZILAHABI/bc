-- Every table in contracts/02_database_schema.md, plus the rule-v1 seed row.

CREATE TABLE schema_migrations (
    filename   text PRIMARY KEY,
    applied_at timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE markets (
    market_id integer PRIMARY KEY,
    name      text NOT NULL,
    latitude  double precision NOT NULL,
    longitude double precision NOT NULL
);

-- Rows are inserted once and never updated.
CREATE TABLE prices_monthly (
    market_id        integer NOT NULL REFERENCES markets (market_id),
    month            text NOT NULL,
    price_kes_per_kg double precision NOT NULL,
    loaded_at        timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (market_id, month),
    CONSTRAINT prices_monthly_month_format CHECK (month ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
    CONSTRAINT prices_monthly_price_positive CHECK (price_kes_per_kg > 0)
);

-- One row per step, not per whole run.
CREATE TABLE pipeline_runs (
    pipeline_run_id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    month           text NOT NULL,
    step            text NOT NULL,
    trigger         text NOT NULL,
    started_at      timestamptz NOT NULL,
    finished_at     timestamptz,
    status          text NOT NULL,
    error           text,
    data_checksum   text,
    CONSTRAINT pipeline_runs_month_format CHECK (month ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
    CONSTRAINT pipeline_runs_step_known
        CHECK (step IN ('ingest', 'outcomes', 'score', 'evaluate', 'train')),
    CONSTRAINT pipeline_runs_trigger_known
        CHECK (trigger IN ('manual', 'scheduled', 'backfill', 'api')),
    CONSTRAINT pipeline_runs_status_known
        CHECK (status IN ('running', 'success', 'waiting', 'skipped', 'failed')),
    CONSTRAINT pipeline_runs_running_not_finished
        CHECK (status <> 'running' OR finished_at IS NULL)
);

CREATE TABLE model_versions (
    model_version_id text PRIMARY KEY,
    created_at       timestamptz NOT NULL DEFAULT now(),
    model            text NOT NULL,
    params_json      jsonb NOT NULL,
    training_window  text,
    data_checksum    text,
    git_sha          text,
    artifact_path    text,
    status           text NOT NULL,
    CONSTRAINT model_versions_model_known CHECK (model IN ('xgboost', 'rule_3m', 'stub')),
    CONSTRAINT model_versions_training_window_format CHECK (
        training_window ~ '^[0-9]{4}-(0[1-9]|1[0-2])\.\.[0-9]{4}-(0[1-9]|1[0-2])$'
    ),
    CONSTRAINT model_versions_rule_has_no_window
        CHECK (model <> 'rule_3m' OR training_window IS NULL),
    CONSTRAINT model_versions_status_known CHECK (status IN ('candidate', 'active', 'retired'))
);

CREATE UNIQUE INDEX model_versions_one_active ON model_versions (status) WHERE status = 'active';

-- Never updated or deleted.
CREATE TABLE predictions (
    model_version_id text NOT NULL REFERENCES model_versions (model_version_id),
    pipeline_run_id  bigint NOT NULL REFERENCES pipeline_runs (pipeline_run_id),
    market_id        integer NOT NULL REFERENCES markets (market_id),
    month            text NOT NULL,
    score            double precision NOT NULL,
    rank             integer NOT NULL,
    source           text NOT NULL,
    PRIMARY KEY (model_version_id, market_id, month),
    CONSTRAINT predictions_rank_unique UNIQUE (model_version_id, month, rank),
    CONSTRAINT predictions_month_format CHECK (month ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
    CONSTRAINT predictions_score_range CHECK (score >= 0 AND score <= 1),
    CONSTRAINT predictions_rank_positive CHECK (rank >= 1),
    CONSTRAINT predictions_source_known CHECK (source IN ('model', 'rule'))
);

-- Never updated or deleted.
CREATE TABLE unscored_markets (
    model_version_id text NOT NULL REFERENCES model_versions (model_version_id),
    pipeline_run_id  bigint NOT NULL REFERENCES pipeline_runs (pipeline_run_id),
    market_id        integer NOT NULL REFERENCES markets (market_id),
    month            text NOT NULL,
    reason           text NOT NULL,
    PRIMARY KEY (model_version_id, market_id, month),
    CONSTRAINT unscored_markets_month_format CHECK (month ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
    CONSTRAINT unscored_markets_reason_known
        CHECK (reason IN ('no_price_3_months_ago', 'no_price_history'))
);

-- A null label means "no data to judge". It may later become 0 or 1; a 0 or 1 never changes.
CREATE TABLE outcomes (
    market_id   integer NOT NULL,
    month       text NOT NULL,
    label       smallint,
    resolved_at timestamptz NOT NULL,
    PRIMARY KEY (market_id, month),
    FOREIGN KEY (market_id, month) REFERENCES prices_monthly (market_id, month),
    CONSTRAINT outcomes_month_format CHECK (month ~ '^[0-9]{4}-(0[1-9]|1[0-2])$'),
    CONSTRAINT outcomes_label_known CHECK (label IN (0, 1))
);

-- A null value means the metric cannot be computed.
CREATE TABLE evaluation_results (
    model_version_id text NOT NULL REFERENCES model_versions (model_version_id),
    window_label     text NOT NULL,
    metric           text NOT NULL,
    value            double precision,
    PRIMARY KEY (model_version_id, window_label, metric)
);

-- Counts always come from the gate, not from the active model.
CREATE TABLE data_health (
    month             text PRIMARY KEY,
    markets_reporting integer NOT NULL,
    fallback_count    integer NOT NULL,
    missing_lag_count integer NOT NULL,
    not_scored_count  integer NOT NULL,
    CONSTRAINT data_health_month_format CHECK (month ~ '^[0-9]{4}-(0[1-9]|1[0-2])$')
);

INSERT INTO model_versions (model_version_id, model, params_json, status)
VALUES ('rule-v1', 'rule_3m', '{}', 'active');
