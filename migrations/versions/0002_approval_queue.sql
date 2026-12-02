ALTER TABLE nucleo_lab.approval_requests ADD COLUMN resolved_at TIMESTAMPTZ
-- statement
REVOKE INSERT ON nucleo_lab.approval_decisions FROM "policy"
-- statement
CREATE FUNCTION nucleo_lab.resolve_approval(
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
    IF r.expires_at <= moment THEN
        target := 'EXPIRED';
    ELSIF p_decision = 'EXPIRED' THEN
        RETURN 'PENDING';
    ELSE
        target := p_decision;
    END IF;
    IF target = 'APPROVED' THEN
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
        INSERT INTO nucleo_lab.approval_decisions
            (approval_id,payload_hash,actor,decision,decided_at)
            VALUES (p_id,p_hash,p_actor,target,moment);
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
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.resolve_approval(uuid,text,text,text,text) FROM PUBLIC
-- statement
GRANT EXECUTE ON FUNCTION nucleo_lab.resolve_approval(uuid,text,text,text,text) TO "policy"
