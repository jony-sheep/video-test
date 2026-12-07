CREATE TABLE IF NOT EXISTS workspaces (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS sources (
    id TEXT PRIMARY KEY,
    workspace_id TEXT NOT NULL REFERENCES workspaces(id),
    title TEXT NOT NULL,
    platform TEXT NOT NULL DEFAULT '',
    source_url TEXT NOT NULL DEFAULT '',
    creator TEXT NOT NULL DEFAULT '',
    captured_at TIMESTAMPTZ,
    rights_status TEXT NOT NULL DEFAULT 'reference_only',
    media_uri TEXT NOT NULL DEFAULT '',
    file_hash TEXT,
    status TEXT NOT NULL DEFAULT 'draft',
    metadata JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS materials (
    id TEXT PRIMARY KEY,
    source_id TEXT NOT NULL REFERENCES sources(id),
    title TEXT NOT NULL,
    segment_start TEXT NOT NULL,
    segment_end TEXT NOT NULL,
    primary_element_id TEXT,
    status TEXT NOT NULL DEFAULT 'needs_review',
    evidence JSONB NOT NULL DEFAULT '{}'::jsonb,
    analysis JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS elements (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    definition TEXT NOT NULL,
    visual_effect TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'candidate',
    evidence JSONB NOT NULL DEFAULT '{}'::jsonb,
    reproduction JSONB NOT NULL DEFAULT '{}'::jsonb,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS materials_status_idx ON materials(status);
CREATE INDEX IF NOT EXISTS elements_status_idx ON elements(status);
CREATE INDEX IF NOT EXISTS sources_hash_idx ON sources(file_hash);

CREATE TABLE IF NOT EXISTS material_elements (
    material_id TEXT NOT NULL REFERENCES materials(id),
    element_id TEXT NOT NULL REFERENCES elements(id),
    relation TEXT NOT NULL DEFAULT 'demonstrates',
    PRIMARY KEY (material_id, element_id, relation)
);

CREATE TABLE IF NOT EXISTS jobs (
    id BIGSERIAL PRIMARY KEY,
    workspace_id TEXT NOT NULL REFERENCES workspaces(id),
    entity_type TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    stage TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'queued',
    attempts INTEGER NOT NULL DEFAULT 0,
    last_error TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS jobs_claim_idx ON jobs(status, created_at);

CREATE TABLE IF NOT EXISTS ai_runs (
    id BIGSERIAL PRIMARY KEY,
    material_id TEXT REFERENCES materials(id),
    provider TEXT NOT NULL,
    model_name TEXT NOT NULL,
    prompt_version TEXT NOT NULL,
    input_hash TEXT NOT NULL,
    output JSONB,
    estimated_cost NUMERIC(12, 6),
    actual_cost NUMERIC(12, 6),
    status TEXT NOT NULL DEFAULT 'completed',
    created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS approvals (
    id TEXT PRIMARY KEY,
    material_id TEXT NOT NULL REFERENCES materials(id),
    requested_by TEXT NOT NULL,
    approved_by TEXT,
    provider TEXT NOT NULL,
    model_name TEXT NOT NULL,
    request_reason TEXT NOT NULL,
    evidence_hash TEXT NOT NULL,
    estimated_cost NUMERIC(12, 6),
    status TEXT NOT NULL DEFAULT 'pending',
    expires_at TIMESTAMPTZ,
    call_count INTEGER NOT NULL DEFAULT 0,
    decision_note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    approved_at TIMESTAMPTZ
);
