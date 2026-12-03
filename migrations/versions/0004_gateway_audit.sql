CREATE TABLE nucleo_lab.telegram_deliveries (
    recipient bigint NOT NULL, delivery_key text NOT NULL,
    status text NOT NULL DEFAULT 'PENDING' CHECK(status IN ('PENDING','IN_FLIGHT','SENT','UNKNOWN','FAILED')),
    attempts integer NOT NULL DEFAULT 0, fence bigint NOT NULL DEFAULT 0,
    next_attempt_at timestamptz NOT NULL DEFAULT now(), lease_until timestamptz,
    message_id bigint, reason_code text, manual_update bigint,
    created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY(recipient, delivery_key)
)
-- statement
GRANT SELECT, INSERT, UPDATE(status,attempts,fence,next_attempt_at,lease_until,message_id,
    reason_code,manual_update,updated_at) ON nucleo_lab.telegram_deliveries TO "policy"
-- statement
CREATE TABLE nucleo_lab.telegram_cursor (recipient bigint PRIMARY KEY, next_offset bigint NOT NULL)
-- statement
GRANT SELECT, INSERT, UPDATE(next_offset) ON nucleo_lab.telegram_cursor TO "policy"
-- statement
CREATE FUNCTION nucleo_lab.can_notify(p_id uuid,p_hash text) RETURNS boolean
LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,nucleo_lab AS $$
    SELECT EXISTS(SELECT FROM approval_requests r JOIN approval_originals o USING(approval_id)
        WHERE r.approval_id=p_id AND r.payload_hash=p_hash AND o.payload_hash=p_hash
        AND o.payload=r.payload AND r.estado='PENDING' AND expires_at>approval_clock(created_at)
        AND NOT human_absent() AND NOT (SELECT coalesce(bool_or(paused),true) FROM mandates)
        AND r.payload#>>'{event,policy_version}'=(SELECT max(version)::text FROM policy_versions)
        AND r.payload#>>'{event,mandate_version}'=(SELECT max(version)::text FROM mandates))
$$
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.can_notify(uuid,text) FROM PUBLIC
-- statement
GRANT EXECUTE ON FUNCTION nucleo_lab.can_notify(uuid,text) TO "policy"
-- statement
ALTER FUNCTION nucleo_lab.resolve_approval(uuid,text,text,text,text) RENAME TO resolve_approval_0003
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.resolve_approval_0003(uuid,text,text,text,text) FROM "policy"
-- statement
CREATE TABLE nucleo_lab.approval_denials (
    attempt_id uuid PRIMARY KEY, fingerprint text NOT NULL, reason text NOT NULL,
    log_seq bigint NOT NULL REFERENCES nucleo_lab.decision_log(log_seq)
)
-- statement
CREATE FUNCTION nucleo_lab.resolve_approval(
    p_id uuid,p_hash text,p_payload text,p_decision text,p_actor text,p_attempt uuid DEFAULT gen_random_uuid()
) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,nucleo_lab AS $$
DECLARE
    prior approval_denials%ROWTYPE;
    fingerprint text;
    result text;
    body text;
    prev text;
    seq bigint;
    digest text;
    entry text;
    at_time timestamptz;
BEGIN
    IF p_attempt IS NULL THEN RETURN 'CONFLICT'; END IF;
    fingerprint := encode(sha256(convert_to(jsonb_build_array(p_id,p_hash,p_decision,p_actor,
        encode(sha256(convert_to(p_payload,'UTF8')),'hex'))::text,'UTF8')),'hex');
    PERFORM pg_advisory_xact_lock(80305,hashtext(p_attempt::text));
    SELECT * INTO prior FROM approval_denials WHERE attempt_id=p_attempt;
    IF FOUND THEN
        IF prior.fingerprint=fingerprint THEN RETURN prior.reason; END IF;
        RETURN 'CONFLICT';
    END IF;
    result := resolve_approval_0003(p_id,p_hash,p_payload,p_decision,p_actor);
    IF result NOT IN ('PAUSED','STALE','ABSENT') THEN RETURN result; END IF;
    -- Policy supplies an actor claim. Store a pseudonym, without asserting identity.
    SELECT format('{"active_mandate":%s,"active_policy":%s,"actor_claim_sha256":"%s",'
        '"approval_id":"%s","attempt_id":"%s","decision":"%s","expected_hash":"%s",'
        '"identity":"unverified","presented_mandate":%s,"presented_policy":%s,'
        '"reason_code":"%s","type":"approval.denied"}',
        coalesce((SELECT max(version)::text FROM mandates),'null'),
        coalesce((SELECT max(version)::text FROM policy_versions),'null'),
        encode(sha256(convert_to(p_actor,'UTF8')),'hex'),p_id,p_attempt,p_decision,p_hash,
        CASE WHEN jsonb_typeof(payload#>'{event,mandate_version}')='number'
             THEN payload#>>'{event,mandate_version}' ELSE 'null' END,
        CASE WHEN jsonb_typeof(payload#>'{event,policy_version}')='number'
             THEN payload#>>'{event,policy_version}' ELSE 'null' END,result)
        INTO body FROM approval_requests WHERE approval_id=p_id;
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
    INSERT INTO approval_denials VALUES(p_attempt,fingerprint,result,seq);
    RETURN result;
END;
$$
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.resolve_approval(uuid,text,text,text,text,uuid) FROM PUBLIC
-- statement
GRANT EXECUTE ON FUNCTION nucleo_lab.resolve_approval(uuid,text,text,text,text,uuid) TO "policy"
