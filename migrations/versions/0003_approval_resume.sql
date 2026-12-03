ALTER TABLE nucleo_lab.approval_requests
    DROP CONSTRAINT approval_requests_estado_check,
    ADD CONSTRAINT approval_requests_estado_check CHECK
        (estado IN ('PENDING','APPROVED','REJECTED','EXPIRED','SUPERSEDED','CONSUMED')),
    ADD COLUMN created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    ADD COLUMN consumed_at timestamptz
-- statement
UPDATE nucleo_lab.approval_requests r SET created_at=COALESCE(
    (SELECT (o.body->>'occurred_at')::timestamptz FROM nucleo_lab.event_outbox o
     WHERE o.body->>'aggregate_id'=r.approval_id::text
       AND o.body->>'event_type'='approval.requested' LIMIT 1), r.created_at)
-- statement
CREATE TABLE nucleo_lab.approval_originals (
    approval_id uuid PRIMARY KEY REFERENCES nucleo_lab.approval_requests(approval_id),
    payload jsonb NOT NULL, payload_hash text NOT NULL
)
-- statement
INSERT INTO nucleo_lab.approval_originals SELECT approval_id,payload,payload_hash
    FROM nucleo_lab.approval_requests
-- statement
CREATE FUNCTION nucleo_lab.snapshot_approval() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,nucleo_lab AS $$
BEGIN
    INSERT INTO nucleo_lab.approval_originals VALUES (NEW.approval_id,NEW.payload,NEW.payload_hash);
    RETURN NEW;
END;
$$
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.snapshot_approval() FROM PUBLIC
-- statement
CREATE TRIGGER snapshot_approval AFTER INSERT ON nucleo_lab.approval_requests
    FOR EACH ROW EXECUTE FUNCTION nucleo_lab.snapshot_approval()
-- statement
GRANT SELECT ON nucleo_lab.approval_originals,nucleo_lab.approval_decisions TO "core"
-- statement
CREATE FUNCTION nucleo_lab.serialize_mandate() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM pg_advisory_xact_lock(80211::bigint);
    RETURN NEW;
END;
$$
-- statement
CREATE TRIGGER mandate_serialization BEFORE INSERT ON nucleo_lab.mandates
    FOR EACH ROW EXECUTE FUNCTION nucleo_lab.serialize_mandate()
-- statement
CREATE TABLE nucleo_lab.human_clock (
    singleton boolean PRIMARY KEY CHECK(singleton),
    last_seen timestamptz NOT NULL
)
-- statement
INSERT INTO nucleo_lab.human_clock VALUES (TRUE,clock_timestamp())
-- statement
GRANT SELECT ON nucleo_lab.human_clock TO "core","policy"
-- statement
CREATE FUNCTION nucleo_lab.lock_human_clock() RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,nucleo_lab AS $$
BEGIN
    PERFORM 1 FROM nucleo_lab.human_clock WHERE singleton FOR UPDATE;
END;
$$
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.lock_human_clock() FROM PUBLIC
-- statement
GRANT EXECUTE ON FUNCTION nucleo_lab.lock_human_clock() TO "core","policy"
-- statement
CREATE FUNCTION nucleo_lab.human_absent() RETURNS boolean
LANGUAGE sql SET search_path=pg_catalog,nucleo_lab AS $$
    SELECT clock_timestamp()>last_seen+interval '24 hours' FROM nucleo_lab.human_clock
$$
-- statement
CREATE FUNCTION nucleo_lab.approval_clock(p_created timestamptz) RETURNS timestamptz
LANGUAGE sql SET search_path=pg_catalog,nucleo_lab AS $$
    SELECT least(clock_timestamp(),greatest(p_created,last_seen+interval '24 hours'))
    FROM nucleo_lab.human_clock
$$
-- statement
CREATE FUNCTION nucleo_lab.record_human_activity(p_at timestamptz) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,nucleo_lab AS $$
DECLARE prior timestamptz; moment timestamptz; cutoff timestamptz;
BEGIN
    SELECT last_seen INTO prior FROM nucleo_lab.human_clock WHERE singleton FOR UPDATE;
    moment := clock_timestamp();
    IF p_at IS NULL OR p_at>moment OR p_at<moment-interval '5 minutes' OR p_at<=prior THEN
        RETURN FALSE;
    END IF;
    cutoff := prior+interval '24 hours';
    IF moment>cutoff THEN
        UPDATE nucleo_lab.approval_requests
        SET expires_at=expires_at+greatest(interval '0',p_at-greatest(cutoff,created_at))
        WHERE estado IN ('PENDING','APPROVED')
          AND expires_at>greatest(cutoff,created_at);
    END IF;
    UPDATE nucleo_lab.human_clock SET last_seen=p_at WHERE singleton;
    RETURN TRUE;
END;
$$
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.record_human_activity(timestamptz) FROM PUBLIC
-- statement
GRANT EXECUTE ON FUNCTION nucleo_lab.record_human_activity(timestamptz) TO "policy"
-- statement
ALTER TABLE nucleo_lab.actions
    ADD COLUMN estado text NOT NULL DEFAULT 'PROPOSED' CHECK(estado IN ('PROPOSED','AUTHORIZED')),
    ADD COLUMN approval_id uuid UNIQUE REFERENCES nucleo_lab.approval_requests(approval_id),
    ADD COLUMN payload jsonb,
    ADD CONSTRAINT resume_action_body CHECK(approval_id IS NULL OR payload IS NOT NULL)
-- statement
CREATE TABLE nucleo_lab.resume_notices (
    approval_id uuid PRIMARY KEY REFERENCES nucleo_lab.approval_requests(approval_id),
    body text NOT NULL, sent_at timestamptz
)
-- statement
GRANT SELECT,INSERT ON nucleo_lab.resume_notices TO "core"
-- statement
GRANT SELECT,UPDATE(sent_at) ON nucleo_lab.resume_notices TO "policy"
-- statement
CREATE FUNCTION nucleo_lab.lock_resume(p_id uuid)
RETURNS SETOF nucleo_lab.approval_requests
LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,nucleo_lab AS $$
    SELECT * FROM nucleo_lab.approval_requests WHERE approval_id=p_id FOR UPDATE
$$
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.lock_resume(uuid) FROM PUBLIC
-- statement
GRANT EXECUTE ON FUNCTION nucleo_lab.lock_resume(uuid) TO "core"
-- statement
CREATE FUNCTION nucleo_lab.guard_resume_authorization() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,nucleo_lab AS $$
BEGIN
    IF EXISTS (SELECT FROM nucleo_lab.actions a
        JOIN nucleo_lab.approval_requests r ON r.approval_id=a.approval_id
        WHERE a.action_id=NEW.action_id AND (a.estado<>'AUTHORIZED' OR r.estado<>'CONSUMED'))
    THEN RAISE EXCEPTION 'La aprobación aún no fue consumida' USING ERRCODE='42501';
    END IF;
    RETURN NEW;
END;
$$
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.guard_resume_authorization() FROM PUBLIC
-- statement
CREATE TRIGGER guard_resume_authorization BEFORE INSERT ON nucleo_lab.authorizations
    FOR EACH ROW EXECUTE FUNCTION nucleo_lab.guard_resume_authorization()
-- statement
CREATE FUNCTION nucleo_lab.finish_resume(p_id uuid,p_action uuid,p_request text,p_action_text text)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,nucleo_lab AS $$
DECLARE r nucleo_lab.approval_requests%ROWTYPE; a nucleo_lab.actions%ROWTYPE;
BEGIN
    PERFORM pg_advisory_xact_lock_shared(80211::bigint);
    PERFORM pg_advisory_xact_lock_shared(80212::bigint);
    PERFORM nucleo_lab.lock_human_clock();
    SELECT * INTO r FROM nucleo_lab.approval_requests WHERE approval_id=p_id FOR UPDATE;
    IF NOT FOUND OR r.estado<>'APPROVED' OR nucleo_lab.human_absent()
        OR r.expires_at<=nucleo_lab.approval_clock(r.created_at)
        OR (SELECT COALESCE(bool_or(paused),TRUE) FROM nucleo_lab.mandates)
        OR r.payload IS DISTINCT FROM p_request::jsonb
        OR r.payload_hash IS DISTINCT FROM encode(sha256(convert_to(p_request,'UTF8')),'hex')
        OR NOT EXISTS (SELECT FROM nucleo_lab.approval_originals o
            WHERE o.approval_id=p_id AND o.payload=r.payload AND o.payload_hash=r.payload_hash)
        OR NOT EXISTS (SELECT FROM nucleo_lab.approval_decisions d
            WHERE d.approval_id=p_id AND d.decision='APPROVED' AND d.payload_hash=r.payload_hash)
    THEN RAISE EXCEPTION 'Aprobación no vigente' USING ERRCODE='42501'; END IF;
    SELECT * INTO a FROM nucleo_lab.actions WHERE action_id=p_action;
    IF NOT FOUND OR a.approval_id IS DISTINCT FROM p_id OR a.task_id<>r.decision_id
        OR a.capability<>'lab.record' OR a.estado<>'PROPOSED'
        OR NOT EXISTS (SELECT FROM nucleo_lab.capability_registry
                       WHERE capability=a.capability AND enabled)
        OR r.payload#>>'{event,payload,resume_action,capability}' IS DISTINCT FROM a.capability
        OR r.payload#>'{event,payload,resume_action,payload}' IS DISTINCT FROM a.payload
        OR a.payload IS DISTINCT FROM p_action_text::jsonb
        OR a.payload_hash IS DISTINCT FROM encode(sha256(convert_to(p_action_text,'UTF8')),'hex')
        OR r.payload#>>'{event,payload,cost_ceiling,currency}' IS DISTINCT FROM 'MXN'
        OR r.payload#>>'{event,payload,cost_ceiling,minor_units}' IS DISTINCT FROM a.cost_ceiling::text
        OR NOT EXISTS (SELECT FROM nucleo_lab.tasks t WHERE t.task_id=a.task_id
            AND t.project_id=r.project_id AND t.estado='READY' AND t.payload_hash=r.payload_hash
            AND t.mandate_version=(SELECT max(version) FROM nucleo_lab.mandates)
            AND t.policy_version=(SELECT max(version) FROM nucleo_lab.policy_versions)
            AND t.mandate_version::text=r.payload#>>'{event,mandate_version}'
            AND t.policy_version::text=r.payload#>>'{event,policy_version}')
        OR (a.cost_ceiling>0 AND NOT EXISTS (SELECT FROM nucleo_lab.budget_entries b
            WHERE b.action_id=a.action_id AND b.task_id=a.task_id AND b.project_id=r.project_id
              AND b.amount=a.cost_ceiling AND b.status='HELD'))
    THEN RAISE EXCEPTION 'Acción no vinculada o sin reserva' USING ERRCODE='42501'; END IF;
    UPDATE nucleo_lab.approval_requests SET estado='CONSUMED',consumed_at=clock_timestamp()
        WHERE approval_id=p_id;
    UPDATE nucleo_lab.actions SET estado='AUTHORIZED' WHERE action_id=p_action;
    INSERT INTO nucleo_lab.authorizations(action_id,policy_version,payload_hash)
        VALUES(p_action,(r.payload#>>'{event,policy_version}')::integer,a.payload_hash);
END;
$$
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.finish_resume(uuid,uuid,text,text) FROM PUBLIC
-- statement
GRANT EXECUTE ON FUNCTION nucleo_lab.finish_resume(uuid,uuid,text,text) TO "core"
-- statement
CREATE FUNCTION nucleo_lab.invalidate_resume(p_id uuid) RETURNS void
LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,nucleo_lab AS $$
    UPDATE nucleo_lab.approval_requests SET estado='SUPERSEDED'
        WHERE approval_id=p_id AND estado='APPROVED'
$$
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.invalidate_resume(uuid) FROM PUBLIC
-- statement
GRANT EXECUTE ON FUNCTION nucleo_lab.invalidate_resume(uuid) TO "core"
-- statement
CREATE OR REPLACE FUNCTION nucleo_lab.resolve_approval(
    p_id uuid, p_hash text, p_payload text, p_decision text, p_actor text
) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, nucleo_lab AS $$
DECLARE
    r nucleo_lab.approval_requests%ROWTYPE;
    prior nucleo_lab.approval_decisions%ROWTYPE;
    target text;
    moment timestamptz;
    log_at timestamptz;
    seq bigint;
    prev text;
    event_text text;
    event_hash text;
    entry_hash text;
BEGIN
    IF p_decision IS NULL OR p_decision NOT IN ('APPROVED','REJECTED','EXPIRED')
       OR p_actor IS NULL OR length(p_actor) NOT BETWEEN 1 AND 128 THEN
        RETURN 'CONFLICT';
    END IF;
    IF p_decision = 'EXPIRED' AND p_actor <> 'system:expiry' THEN
        RETURN 'CONFLICT';
    END IF;
    PERFORM pg_advisory_xact_lock_shared(80211::bigint);
    PERFORM pg_advisory_xact_lock_shared(80212::bigint);
    PERFORM nucleo_lab.lock_human_clock();
    SELECT * INTO r FROM nucleo_lab.approval_requests
        WHERE approval_id=p_id FOR UPDATE;
    IF NOT FOUND THEN RETURN 'NOT_FOUND'; END IF;
    -- Compare both the exact hashed bytes and the semantic stored JSON.
    IF p_hash IS DISTINCT FROM r.payload_hash
       OR encode(sha256(convert_to(p_payload,'UTF8')),'hex') IS DISTINCT FROM r.payload_hash
       OR p_payload::jsonb IS DISTINCT FROM r.payload THEN
        RETURN 'CONFLICT';
    END IF;
    IF r.estado <> 'PENDING' THEN
        IF r.estado IN ('APPROVED','REJECTED') THEN
            SELECT * INTO prior FROM nucleo_lab.approval_decisions WHERE approval_id=p_id;
            IF NOT FOUND OR prior.decision <> p_decision OR prior.actor <> p_actor
               OR prior.payload_hash <> p_hash THEN RETURN 'CONFLICT'; END IF;
        END IF;
        RETURN r.estado;
    END IF;
    moment := clock_timestamp();
    IF r.expires_at <= nucleo_lab.approval_clock(r.created_at) THEN
        target := 'EXPIRED';
    ELSIF p_decision = 'EXPIRED' THEN
        RETURN 'PENDING';
    ELSE
        IF nucleo_lab.human_absent() THEN RETURN 'ABSENT'; END IF;
        target := p_decision;
    END IF;
    IF target = 'APPROVED' THEN
        IF NOT EXISTS (SELECT FROM nucleo_lab.approval_originals o
            WHERE o.approval_id=r.approval_id AND o.payload_hash=r.payload_hash
              AND o.payload=r.payload) THEN RETURN 'STALE'; END IF;
        IF (SELECT COALESCE(bool_or(paused),TRUE) FROM nucleo_lab.mandates) THEN
            RETURN 'PAUSED';
        END IF;
        IF (r.payload #>> '{event,policy_version}') IS DISTINCT FROM
              (SELECT max(version)::text FROM nucleo_lab.policy_versions)
           OR (r.payload #>> '{event,mandate_version}') IS DISTINCT FROM
              (SELECT max(version)::text FROM nucleo_lab.mandates) THEN
            RETURN 'STALE';
        END IF;
    END IF;
    IF target IN ('APPROVED','REJECTED') THEN
        PERFORM nucleo_lab.record_human_activity(moment);
        INSERT INTO nucleo_lab.approval_decisions
            (approval_id,payload_hash,actor,decision,decided_at)
            VALUES (p_id,p_hash,p_actor,target,moment);
        INSERT INTO nucleo_lab.event_outbox (event_id,source_id,body)
        SELECT e, p_id, (r.payload->'event') || jsonb_build_object(
            'event_id',e,'event_type','approval.decided','occurred_at',moment,
            'producer_id','nucleo.policy','producer_role','policy',
            'causation_id',r.payload#>>'{event,event_id}',
            'aggregate_type','approval','aggregate_id',p_id,'aggregate_version',2,
            'task_id',NULL,'payload',jsonb_build_object('approval_id',p_id,
                'decision_id',r.decision_id,'decision',target,'payload_hash',p_hash))
        FROM (SELECT gen_random_uuid() AS e) AS new_event;
    ELSE
        p_actor := 'system:expiry';
    END IF;
    UPDATE nucleo_lab.approval_requests SET estado=target,resolved_at=moment
        WHERE approval_id=p_id;
    -- Same transaction and advisory lock as the existing append-only hash chain.
    PERFORM pg_advisory_xact_lock(80213::bigint);
    SELECT d.log_seq,d.entry_hash INTO seq,prev
        FROM nucleo_lab.decision_log d ORDER BY d.log_seq DESC LIMIT 1;
    seq := COALESCE(seq,0)+1;
    prev := COALESCE(prev,repeat('0',64));
    log_at := clock_timestamp();
    event_text := format(
        '{"actor":%s,"approval_id":%s,"payload_hash":%s,"state":%s,"type":"approval.resolved"}',
        to_json(p_actor),to_json(p_id::text),to_json(p_hash),to_json(target));
    event_hash := encode(sha256(convert_to(event_text,'UTF8')),'hex');
    entry_hash := encode(sha256(convert_to(format(
        '{"at":"%s","payload_hash":"%s","prev_hash":"%s","seq":%s}',
        to_char(log_at AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS.US"+00:00"'),
        event_hash,prev,seq),'UTF8')),'hex');
    INSERT INTO nucleo_lab.decision_log
        (log_seq,event_text,payload_hash,prev_hash,entry_hash,creado_en)
        VALUES (seq,event_text,event_hash,prev,entry_hash,log_at);
    RETURN target;
END;
$$
