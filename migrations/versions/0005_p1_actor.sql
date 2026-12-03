-- Etapa A LAB. Sin cambio de roles de servicio ni catálogo de actores.
CREATE SCHEMA nucleo_p1_crypto AUTHORIZATION postgres
-- statement
REVOKE ALL ON SCHEMA nucleo_p1_crypto FROM PUBLIC, "policy", "core", "executor", "verifier", "audit"
-- statement
CREATE EXTENSION pgcrypto WITH SCHEMA nucleo_p1_crypto
-- statement
CREATE TABLE nucleo_lab.approval_signing_key (
    singleton boolean PRIMARY KEY CHECK(singleton),
    secret bytea NOT NULL CHECK(octet_length(secret)=32)
)
-- statement
REVOKE ALL ON nucleo_lab.approval_signing_key FROM PUBLIC, "policy", "core", "executor", "verifier", "audit"
-- statement
CREATE TABLE nucleo_lab.approval_signed_attempts (
    attempt_id uuid PRIMARY KEY, signed_at bigint NOT NULL,
    signature_hash text NOT NULL, result text NOT NULL
)
-- statement
REVOKE ALL ON nucleo_lab.approval_signed_attempts FROM PUBLIC, "policy", "core", "executor", "verifier", "audit"
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.resolve_approval_0003(uuid,text,text,text,text) FROM PUBLIC, "policy", "core", "executor", "verifier", "audit"
-- statement
CREATE FUNCTION nucleo_lab.resolve_approval_p1_inner(
    p_id uuid, p_hash text, p_payload text, p_decision text, p_actor text,
    p_attempt uuid, p_signature_hash text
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
    IF p_decision IN ('APPROVED','REJECTED') AND (p_attempt IS NULL
       OR p_signature_hash IS NULL OR p_signature_hash !~ '^[0-9a-f]{64}$'
       OR p_actor LIKE 'system:%') THEN RETURN 'CONFLICT'; END IF;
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
    IF target IN ('APPROVED','REJECTED') THEN
        event_text := (event_text::jsonb || jsonb_build_object(
            'attempt_id',p_attempt,'identity_verified',true,
            'signature_scheme','HMAC-SHA256','signature_hash',p_signature_hash))::text;
    ELSE
        event_text := (event_text::jsonb || jsonb_build_object(
            'identity_type','system','identity_verified',false))::text;
    END IF;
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
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.resolve_approval_p1_inner(uuid,text,text,text,text,uuid,text) FROM PUBLIC, "policy", "core", "executor", "verifier", "audit"
-- statement
CREATE OR REPLACE FUNCTION nucleo_lab.resolve_approval(
    p_id uuid,p_hash text,p_payload text,p_decision text,p_actor text,p_attempt uuid DEFAULT gen_random_uuid()
) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,nucleo_lab AS $$
BEGIN
    IF p_decision IS DISTINCT FROM 'EXPIRED' OR p_actor IS DISTINCT FROM 'system:expiry' THEN
        RETURN 'CONFLICT';
    END IF;
    RETURN resolve_approval_p1_inner(p_id,p_hash,p_payload,p_decision,p_actor,NULL,NULL);
END;
$$
-- statement
CREATE FUNCTION nucleo_lab.approval_signature_timestamp(p_attempt uuid) RETURNS bigint
LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,nucleo_lab AS $$
    SELECT signed_at FROM approval_signed_attempts WHERE attempt_id=p_attempt
$$
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.approval_signature_timestamp(uuid) FROM PUBLIC
-- statement
GRANT EXECUTE ON FUNCTION nucleo_lab.approval_signature_timestamp(uuid) TO "policy"
-- statement
CREATE FUNCTION nucleo_lab.resolve_approval(
    p_id uuid,p_hash text,p_payload text,p_decision text,p_actor text,
    p_attempt uuid,p_timestamp bigint,p_signature text
) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,nucleo_lab AS $$
DECLARE
    secret_key bytea;
    expected bytea;
    supplied bytea;
    mismatch integer := 0;
    i integer;
    signature_digest text;
    prior approval_signed_attempts%ROWTYPE;
    result text;
    body text;
    prev text;
    seq bigint;
    digest text;
    entry text;
    at_time timestamptz;
BEGIN
    IF p_id IS NULL OR p_hash IS NULL OR p_hash !~ '^[0-9a-f]{64}$'
       OR p_payload IS NULL OR p_decision IS NULL OR p_decision NOT IN ('APPROVED','REJECTED')
       OR p_actor IS NULL OR length(p_actor) NOT BETWEEN 1 AND 128 OR p_actor LIKE 'system:%'
       OR p_attempt IS NULL OR p_timestamp IS NULL OR p_signature IS NULL
       OR p_signature !~ '^[0-9a-f]{64}$' THEN RETURN 'CONFLICT'; END IF;
    IF encode(sha256(convert_to(p_payload,'UTF8')),'hex') IS DISTINCT FROM p_hash THEN
        RETURN 'CONFLICT';
    END IF;
    SELECT secret INTO secret_key FROM approval_signing_key WHERE singleton;
    IF NOT FOUND THEN RETURN 'CONFLICT'; END IF;
    expected := nucleo_p1_crypto.hmac(convert_to(format('CTX-II:P1:A:v1|%s|%s|%s|%s|%s|%s',
        p_id,p_hash,p_decision,p_attempt,p_timestamp,encode(convert_to(p_actor,'UTF8'),'hex')),'UTF8'),
        secret_key,'sha256');
    supplied := decode(p_signature,'hex');
    FOR i IN 0..31 LOOP
        mismatch := mismatch | (get_byte(expected,i) # get_byte(supplied,i));
    END LOOP;
    IF mismatch <> 0 THEN RETURN 'CONFLICT'; END IF;
    signature_digest := encode(sha256(supplied),'hex');
    PERFORM pg_advisory_xact_lock(80305,hashtext(p_attempt::text));
    SELECT * INTO prior FROM approval_signed_attempts WHERE attempt_id=p_attempt;
    IF FOUND THEN
        IF prior.signature_hash=signature_digest AND prior.signed_at=p_timestamp THEN
            RETURN prior.result;
        END IF;
        RETURN 'CONFLICT';
    END IF;
    -- An exact committed replay above is a receipt, not a new decision.
    IF abs(extract(epoch FROM clock_timestamp())-p_timestamp)>300 THEN RETURN 'CONFLICT'; END IF;
    -- Never reinterpret a previously consumed R05 denial as a new signed attempt.
    IF EXISTS(SELECT 1 FROM approval_denials WHERE attempt_id=p_attempt) THEN RETURN 'CONFLICT'; END IF;
    result := resolve_approval_p1_inner(p_id,p_hash,p_payload,p_decision,p_actor,p_attempt,signature_digest);
    IF result IN ('PAUSED','STALE','ABSENT') THEN
        SELECT jsonb_build_object(
            'active_mandate',(SELECT max(version) FROM mandates),
            'active_policy',(SELECT max(version) FROM policy_versions),
            'actor_claim_sha256',encode(sha256(convert_to(p_actor,'UTF8')),'hex'),
            'approval_id',p_id,'attempt_id',p_attempt,'decision',p_decision,'expected_hash',p_hash,
            'identity_verified',true,'signature_scheme','HMAC-SHA256','signature_hash',signature_digest,
            'presented_mandate',CASE WHEN jsonb_typeof(payload#>'{event,mandate_version}')='number'
                THEN payload#>'{event,mandate_version}' ELSE NULL END,
            'presented_policy',CASE WHEN jsonb_typeof(payload#>'{event,policy_version}')='number'
                THEN payload#>'{event,policy_version}' ELSE NULL END,
            'reason_code',result,'type','approval.denied')::text INTO body
            FROM approval_requests WHERE approval_id=p_id;
        PERFORM pg_advisory_xact_lock(80213::bigint);
        SELECT d.log_seq,d.entry_hash INTO seq,prev FROM decision_log d ORDER BY log_seq DESC LIMIT 1;
        seq := coalesce(seq,0)+1;
        prev := coalesce(prev,repeat('0',64));
        at_time := clock_timestamp();
        digest := encode(sha256(convert_to(body,'UTF8')),'hex');
        entry := encode(sha256(convert_to(format(
            '{"at":"%s","payload_hash":"%s","prev_hash":"%s","seq":%s}',
            to_char(at_time AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS.US"+00:00"'),
            digest,prev,seq),'UTF8')),'hex');
        INSERT INTO decision_log(log_seq,event_text,payload_hash,prev_hash,entry_hash,creado_en)
            VALUES(seq,body,digest,prev,entry,at_time);
        INSERT INTO approval_denials VALUES(p_attempt,signature_digest,result,seq);
    END IF;
    INSERT INTO approval_signed_attempts VALUES(p_attempt,p_timestamp,signature_digest,result);
    RETURN result;
END;
$$
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.resolve_approval(uuid,text,text,text,text,uuid,bigint,text) FROM PUBLIC
-- statement
GRANT EXECUTE ON FUNCTION nucleo_lab.resolve_approval(uuid,text,text,text,text,uuid,bigint,text) TO "policy"
