CREATE EXTENSION IF NOT EXISTS vector
-- statement
CREATE SCHEMA nucleo_lab
-- statement
REVOKE ALL ON SCHEMA nucleo_lab FROM PUBLIC
-- statement
CREATE TABLE nucleo_lab.projects (
    id UUID PRIMARY KEY,
    name TEXT NOT NULL,
    objective TEXT NOT NULL,
    status TEXT NOT NULL,
    autonomous_budget_mxn NUMERIC(6,2) NOT NULL CHECK (autonomous_budget_mxn BETWEEN 0 AND 300),
    autonomous_task_budget_mxn NUMERIC(6,2) NOT NULL
        CHECK (autonomous_task_budget_mxn BETWEEN 0 AND 50)
)
-- statement
CREATE TABLE nucleo_lab.mandates (
    version INTEGER PRIMARY KEY CHECK (version > 0),
    paused BOOLEAN NOT NULL DEFAULT FALSE
)
-- statement
CREATE TABLE nucleo_lab.policy_versions (
    version INTEGER PRIMARY KEY CHECK (version > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
)
-- statement
CREATE FUNCTION nucleo_lab.serialize_policy() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM pg_advisory_xact_lock(80212::bigint);
    RETURN NEW;
END;
$$
-- statement
CREATE TRIGGER policy_serialization BEFORE INSERT ON nucleo_lab.policy_versions
FOR EACH ROW EXECUTE FUNCTION nucleo_lab.serialize_policy()
-- statement
CREATE TABLE nucleo_lab.capability_registry (
    capability TEXT PRIMARY KEY,
    enabled BOOLEAN NOT NULL DEFAULT TRUE
)
-- statement
CREATE TABLE nucleo_lab.artifact_refs (
    artifact_id UUID PRIMARY KEY,
    sha256 TEXT NOT NULL CHECK (sha256 ~ '^[a-f0-9]{64}$'),
    media_type TEXT NOT NULL,
    size_bytes BIGINT NOT NULL CHECK (size_bytes >= 0)
)
-- statement
CREATE TABLE nucleo_lab.tasks (
    task_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    trace_id UUID NOT NULL,
    project_id UUID NOT NULL REFERENCES nucleo_lab.projects(id),
    mandate_version INTEGER NOT NULL REFERENCES nucleo_lab.mandates(version),
    policy_version INTEGER NOT NULL REFERENCES nucleo_lab.policy_versions(version),
    spec_ref UUID NOT NULL REFERENCES nucleo_lab.artifact_refs(artifact_id),
    estado TEXT NOT NULL CHECK (estado IN (
        'CREATED','READY','ASSIGNED','RUNNING','WAITING_APPROVAL','RECONCILING',
        'VERIFYING','CORRECTING','BLOCKED','ACCEPTED','ABANDONED'
    )),
    state_version INTEGER NOT NULL DEFAULT 1 CHECK (state_version > 0),
    assigned_agent TEXT,
    cost_accumulated BIGINT NOT NULL DEFAULT 0 CHECK (cost_accumulated >= 0),
    reason_code TEXT,
    reason TEXT,
    payload_hash TEXT NOT NULL CHECK (payload_hash ~ '^[a-f0-9]{64}$'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (task_id, project_id)
)
-- statement
CREATE TABLE nucleo_lab.task_attempts (
    task_id UUID NOT NULL REFERENCES nucleo_lab.tasks(task_id),
    fence BIGINT NOT NULL CHECK (fence > 0),
    attempt_id UUID NOT NULL UNIQUE,
    worker TEXT NOT NULL,
    lease_until TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (task_id, fence)
)
-- statement
CREATE TABLE nucleo_lab.actions (
    action_id UUID PRIMARY KEY,
    task_id UUID NOT NULL REFERENCES nucleo_lab.tasks(task_id),
    capability TEXT NOT NULL REFERENCES nucleo_lab.capability_registry(capability),
    effect_key TEXT NOT NULL UNIQUE CHECK (effect_key <> ''),
    cost_ceiling BIGINT NOT NULL CHECK (cost_ceiling BETWEEN 0 AND 5000),
    payload_hash TEXT NOT NULL CHECK (payload_hash ~ '^[a-f0-9]{64}$'),
    UNIQUE (action_id, payload_hash),
    UNIQUE (action_id, effect_key)
)
-- statement
CREATE TABLE nucleo_lab.authorizations (
    action_id UUID NOT NULL,
    policy_version INTEGER NOT NULL REFERENCES nucleo_lab.policy_versions(version),
    payload_hash TEXT NOT NULL,
    PRIMARY KEY (action_id, policy_version),
    FOREIGN KEY (action_id, payload_hash)
        REFERENCES nucleo_lab.actions(action_id, payload_hash)
)
-- statement
CREATE TABLE nucleo_lab.effect_receipts (
    effect_key TEXT PRIMARY KEY,
    action_id UUID NOT NULL UNIQUE,
    fence BIGINT NOT NULL CHECK (fence > 0),
    policy_version INTEGER NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('UNKNOWN','CONFIRMED')),
    receipt JSONB,
    CHECK ((status = 'CONFIRMED') = (receipt IS NOT NULL)),
    FOREIGN KEY (action_id, effect_key) REFERENCES nucleo_lab.actions(action_id, effect_key),
    FOREIGN KEY (action_id, policy_version)
        REFERENCES nucleo_lab.authorizations(action_id, policy_version)
)
-- statement
CREATE TABLE nucleo_lab.budget_accounts (
    project_id UUID NOT NULL REFERENCES nucleo_lab.projects(id),
    period DATE NOT NULL CHECK (EXTRACT(DAY FROM period) = 1),
    autorizado BIGINT NOT NULL CHECK (autorizado BETWEEN 0 AND 30000),
    confirmado BIGINT NOT NULL DEFAULT 0 CHECK (confirmado >= 0),
    exposicion BIGINT NOT NULL DEFAULT 0 CHECK (exposicion BETWEEN 0 AND 10000),
    retenciones BIGINT NOT NULL DEFAULT 0 CHECK (retenciones >= 0),
    CHECK (confirmado + exposicion + retenciones <= autorizado),
    PRIMARY KEY (project_id, period)
)
-- statement
CREATE TABLE nucleo_lab.budget_entries (
    reservation_id UUID PRIMARY KEY,
    project_id UUID NOT NULL,
    period DATE NOT NULL,
    task_id UUID,
    action_id UUID NOT NULL UNIQUE,
    amount BIGINT NOT NULL CHECK (amount > 0),
    actual BIGINT CHECK (actual BETWEEN 0 AND amount),
    status TEXT NOT NULL CHECK (status IN ('HELD','EXPOSED','CONFIRMED','RELEASED')),
    CHECK ((status = 'CONFIRMED') = (actual IS NOT NULL)),
    FOREIGN KEY (project_id, period) REFERENCES nucleo_lab.budget_accounts(project_id, period),
    FOREIGN KEY (task_id, project_id) REFERENCES nucleo_lab.tasks(task_id, project_id)
)
-- statement
CREATE INDEX budget_entries_task ON nucleo_lab.budget_entries (task_id)
-- statement
CREATE TABLE nucleo_lab.approval_requests (
    approval_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    decision_id UUID NOT NULL UNIQUE,
    project_id UUID NOT NULL REFERENCES nucleo_lab.projects(id),
    reservation_type TEXT NOT NULL CHECK (reservation_type IN ('PRESUPUESTO','PROYECTO')),
    payload JSONB NOT NULL,
    payload_hash TEXT NOT NULL CHECK (payload_hash ~ '^[a-f0-9]{64}$'),
    estado TEXT NOT NULL CHECK (estado IN ('PENDING','APPROVED','REJECTED','EXPIRED','SUPERSEDED')),
    expires_at TIMESTAMPTZ NOT NULL,
    UNIQUE (approval_id, payload_hash)
)
-- statement
CREATE TABLE nucleo_lab.approval_decisions (
    approval_id UUID PRIMARY KEY,
    payload_hash TEXT NOT NULL,
    actor TEXT NOT NULL,
    decision TEXT NOT NULL CHECK (decision IN ('APPROVED','REJECTED')),
    decided_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    FOREIGN KEY (approval_id, payload_hash)
        REFERENCES nucleo_lab.approval_requests(approval_id, payload_hash)
)
-- statement
CREATE TABLE nucleo_lab.event_outbox (
    event_id UUID PRIMARY KEY,
    source_id UUID NOT NULL UNIQUE,
    body JSONB NOT NULL,
    delivered_at TIMESTAMPTZ
)
-- statement
CREATE TABLE nucleo_lab.event_inbox (
    event_id UUID PRIMARY KEY,
    payload_hash TEXT NOT NULL CHECK (payload_hash ~ '^[a-f0-9]{64}$'),
    applied BOOLEAN NOT NULL
)
-- statement
CREATE TABLE nucleo_lab.decision_log (
    log_seq BIGINT PRIMARY KEY CHECK (log_seq > 0),
    event_text TEXT NOT NULL CHECK (jsonb_typeof(event_text::jsonb) = 'object'),
    payload_hash TEXT NOT NULL CHECK (payload_hash ~ '^[a-f0-9]{64}$'),
    prev_hash TEXT NOT NULL CHECK (prev_hash ~ '^[a-f0-9]{64}$'),
    entry_hash TEXT NOT NULL UNIQUE CHECK (entry_hash ~ '^[a-f0-9]{64}$'),
    creado_en TIMESTAMPTZ NOT NULL,
    UNIQUE (log_seq, entry_hash)
)
-- statement
CREATE FUNCTION nucleo_lab.reject_log_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'decision_log es append-only' USING ERRCODE = '55000';
END;
$$
-- statement
CREATE TRIGGER decision_log_append_only
BEFORE UPDATE OR DELETE OR TRUNCATE ON nucleo_lab.decision_log
FOR EACH STATEMENT EXECUTE FUNCTION nucleo_lab.reject_log_mutation()
-- statement
ALTER TABLE nucleo_lab.decision_log ENABLE ALWAYS TRIGGER decision_log_append_only
-- statement
CREATE TABLE nucleo_lab.objective_coverage (
    task_id UUID NOT NULL REFERENCES nucleo_lab.tasks(task_id),
    criterion_id TEXT NOT NULL,
    required BOOLEAN NOT NULL,
    PRIMARY KEY (task_id, criterion_id)
)
-- statement
CREATE TABLE nucleo_lab.verification_runs (
    run_id UUID PRIMARY KEY,
    task_id UUID NOT NULL REFERENCES nucleo_lab.tasks(task_id),
    state_version INTEGER NOT NULL CHECK (state_version > 0),
    verdict TEXT NOT NULL CHECK (verdict IN ('PASS','FAIL')),
    criteria JSONB NOT NULL CHECK (jsonb_typeof(criteria) = 'object')
)
-- statement
CREATE INDEX verification_runs_state ON nucleo_lab.verification_runs (task_id, state_version)
-- statement
CREATE TABLE nucleo_lab.review_checkpoints (
    log_seq BIGINT NOT NULL,
    entry_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (log_seq, entry_hash),
    FOREIGN KEY (log_seq, entry_hash) REFERENCES nucleo_lab.decision_log(log_seq, entry_hash)
)
-- statement
CREATE TABLE nucleo_lab.audit_anchors (
    log_seq BIGINT NOT NULL,
    entry_hash TEXT NOT NULL,
    sink TEXT NOT NULL CHECK (sink IN ('git','gist')),
    anchored_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (log_seq, entry_hash, sink),
    FOREIGN KEY (log_seq, entry_hash)
        REFERENCES nucleo_lab.review_checkpoints(log_seq, entry_hash)
)
-- statement
INSERT INTO nucleo_lab.mandates (version) VALUES (1)
-- statement
INSERT INTO nucleo_lab.policy_versions (version) VALUES (1)
-- statement
INSERT INTO nucleo_lab.capability_registry (capability) VALUES ('lab.record')
-- statement
GRANT USAGE ON SCHEMA nucleo_lab TO "core", "policy", "executor", "verifier", "audit"
-- statement
GRANT SELECT ON nucleo_lab.projects, nucleo_lab.mandates, nucleo_lab.policy_versions,
    nucleo_lab.capability_registry, nucleo_lab.verification_runs,
    nucleo_lab.objective_coverage, nucleo_lab.effect_receipts, nucleo_lab.audit_anchors TO "core"
-- statement
GRANT UPDATE (paused) ON nucleo_lab.mandates TO "core"
-- statement
GRANT SELECT, INSERT ON nucleo_lab.tasks, nucleo_lab.artifact_refs, nucleo_lab.actions,
    nucleo_lab.approval_requests, nucleo_lab.event_inbox, nucleo_lab.event_outbox,
    nucleo_lab.decision_log, nucleo_lab.review_checkpoints TO "core"
-- statement
GRANT UPDATE (estado, state_version, reason_code, reason) ON nucleo_lab.tasks TO "core"
-- statement
GRANT SELECT, INSERT, UPDATE ON nucleo_lab.budget_accounts, nucleo_lab.budget_entries TO "core"
-- statement
GRANT SELECT ON nucleo_lab.actions, nucleo_lab.approval_requests TO "policy"
-- statement
GRANT SELECT, INSERT ON nucleo_lab.policy_versions, nucleo_lab.authorizations,
    nucleo_lab.approval_decisions TO "policy"
-- statement
GRANT SELECT ON nucleo_lab.projects, nucleo_lab.mandates, nucleo_lab.policy_versions, nucleo_lab.tasks,
    nucleo_lab.actions, nucleo_lab.authorizations, nucleo_lab.capability_registry TO "executor"
-- statement
GRANT SELECT, INSERT ON nucleo_lab.task_attempts, nucleo_lab.effect_receipts TO "executor"
-- statement
GRANT UPDATE (lease_until) ON nucleo_lab.task_attempts TO "executor"
-- statement
GRANT UPDATE (status, receipt) ON nucleo_lab.effect_receipts TO "executor"
-- statement
GRANT SELECT ON nucleo_lab.budget_accounts, nucleo_lab.budget_entries TO "executor"
-- statement
GRANT UPDATE (exposicion, retenciones, confirmado) ON nucleo_lab.budget_accounts TO "executor"
-- statement
GRANT UPDATE (status, actual) ON nucleo_lab.budget_entries TO "executor"
-- statement
GRANT SELECT ON nucleo_lab.tasks, nucleo_lab.objective_coverage,
    nucleo_lab.effect_receipts TO "verifier"
-- statement
GRANT SELECT, INSERT ON nucleo_lab.verification_runs TO "verifier"
-- statement
GRANT SELECT ON nucleo_lab.decision_log, nucleo_lab.review_checkpoints,
    nucleo_lab.audit_anchors TO "audit"
-- statement
GRANT INSERT ON nucleo_lab.audit_anchors TO "audit"
