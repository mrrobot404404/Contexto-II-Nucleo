-- P1-B LAB. El propietario aprovisiona el mismo operador privado autorizado en el gateway.
CREATE TABLE nucleo_lab.presence_operator (
    singleton boolean PRIMARY KEY CHECK (singleton),
    actor_id bigint NOT NULL CHECK (actor_id > 0)
)
-- statement
CREATE TABLE nucleo_lab.presence_keys (
    kid text COLLATE "C" PRIMARY KEY CHECK (kid ~ '^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$'),
    actor_id bigint NOT NULL CHECK (actor_id > 0),
    material bytea CHECK (octet_length(material) = 32),
    key_hash bytea NOT NULL UNIQUE CHECK (octet_length(key_hash) = 32)
)
-- statement
CREATE TABLE nucleo_lab.presence_receipts (
    actor_id bigint NOT NULL, nonce bigint NOT NULL,
    fingerprint bytea NOT NULL CHECK (octet_length(fingerprint) = 32),
    confirmed boolean NOT NULL, PRIMARY KEY (actor_id, nonce)
)
-- statement
REVOKE ALL ON nucleo_lab.presence_operator, nucleo_lab.presence_keys, nucleo_lab.presence_receipts
    FROM PUBLIC, "core", "policy", "executor", "verifier", "audit"
-- statement
-- Solo hay una transición de material permitido: de clave activa a retirada.
CREATE FUNCTION nucleo_lab.guard_presence_key() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,pg_temp AS $$
BEGIN
    IF TG_OP = 'INSERT' THEN
        PERFORM pg_advisory_xact_lock(80308::bigint);
        IF NEW.material IS NULL OR EXISTS (
            SELECT 1 FROM nucleo_lab.approval_signing_key WHERE secret = NEW.material
        ) THEN RAISE EXCEPTION 'Se requiere material independiente de presencia'; END IF;
        NEW.key_hash := sha256(NEW.material);
        RETURN NEW;
    END IF;
    IF TG_OP = 'UPDATE' THEN
        IF NEW.kid = OLD.kid AND NEW.actor_id = OLD.actor_id
           AND NEW.key_hash = OLD.key_hash AND NEW.material IS NULL THEN
            RETURN NEW;
        END IF;
    END IF;
    RAISE EXCEPTION 'El identificador de presencia es permanente y solo admite revocación';
END;
$$
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.guard_presence_key() FROM PUBLIC
-- statement
CREATE TRIGGER immutable_presence_key BEFORE INSERT OR UPDATE OR DELETE ON nucleo_lab.presence_keys
    FOR EACH ROW EXECUTE FUNCTION nucleo_lab.guard_presence_key()
-- statement
CREATE FUNCTION nucleo_lab.guard_approval_key_domain() RETURNS trigger
LANGUAGE plpgsql SET search_path=pg_catalog,pg_temp AS $$
BEGIN
    PERFORM pg_advisory_xact_lock(80308::bigint);
    IF EXISTS (SELECT 1 FROM nucleo_lab.presence_keys WHERE key_hash = sha256(NEW.secret)) THEN
        RAISE EXCEPTION 'Se requiere material independiente de aprobación';
    END IF;
    RETURN NEW;
END;
$$
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.guard_approval_key_domain() FROM PUBLIC
-- statement
CREATE TRIGGER independent_approval_key BEFORE INSERT OR UPDATE ON nucleo_lab.approval_signing_key
    FOR EACH ROW EXECUTE FUNCTION nucleo_lab.guard_approval_key_domain()
-- statement
ALTER FUNCTION nucleo_lab.record_human_activity(timestamptz) SET search_path = pg_catalog,nucleo_lab,pg_temp
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.record_human_activity(timestamptz)
    FROM PUBLIC, "core", "policy", "executor", "verifier", "audit"
-- statement
CREATE FUNCTION nucleo_lab.verify_presence(
    p_version integer, p_kid text, p_actor bigint, p_chat bigint,
    p_time bigint, p_nonce bigint, p_mac text
) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,pg_temp AS $$
DECLARE
    body bytea;
    supplied bytea;
    expected bytea;
    key_material bytea;
    event_fingerprint bytea;
    receipt nucleo_lab.presence_receipts%ROWTYPE;
    mismatch integer := 0;
    i integer;
    applied boolean;
BEGIN
    IF p_version IS DISTINCT FROM 1 OR p_kid IS NULL OR octet_length(p_kid) NOT BETWEEN 1 AND 64
       OR p_kid COLLATE "C" !~ '^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$'
       OR p_actor IS NULL OR p_actor <= 0 OR p_chat IS DISTINCT FROM p_actor
       OR p_time IS NULL OR p_time NOT BETWEEN 1 AND 4102444799
       OR p_nonce IS NULL OR p_nonce < 0 OR p_mac IS NULL OR octet_length(p_mac) <> 64
       OR p_mac COLLATE "C" !~ '^[0-9a-f]{64}$' THEN RETURN false; END IF;

    -- La identidad vigente es necesaria incluso para leer un recibo tras la rotación.
    PERFORM 1 FROM nucleo_lab.presence_operator WHERE singleton AND actor_id = p_actor FOR SHARE;
    IF NOT FOUND THEN RETURN false; END IF;
    body := convert_to(format('CTX-II:P1:presence:v1|%s|telegram:%s|private:%s|%s|%s',
                             p_kid, p_actor, p_chat, p_time, p_nonce), 'UTF8');
    supplied := decode(p_mac, 'hex');
    event_fingerprint := sha256(body || supplied);
    PERFORM pg_advisory_xact_lock(80307, hashtext(format('%s/%s', p_actor, p_nonce)));
    SELECT * INTO receipt FROM nucleo_lab.presence_receipts
        WHERE actor_id = p_actor AND nonce = p_nonce;
    IF FOUND THEN
        RETURN receipt.fingerprint = event_fingerprint AND receipt.confirmed;
    END IF;

    SELECT material INTO key_material FROM nucleo_lab.presence_keys
        WHERE kid = p_kid AND actor_id = p_actor AND material IS NOT NULL FOR SHARE;
    IF NOT FOUND THEN RETURN false; END IF;
    expected := nucleo_p1_crypto.hmac(body, key_material, 'sha256');
    FOR i IN 0..31 LOOP
        mismatch := mismatch | (get_byte(expected,i) # get_byte(supplied,i));
    END LOOP;
    IF mismatch <> 0 THEN RETURN false; END IF;

    -- 0003 serializa reloj y TTL. Un recibo negativo conserva también su resultado.
    applied := nucleo_lab.record_human_activity(to_timestamp(p_time::double precision));
    INSERT INTO nucleo_lab.presence_receipts(actor_id,nonce,fingerprint,confirmed)
        VALUES (p_actor,p_nonce,event_fingerprint,applied);
    RETURN applied;
END;
$$
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.verify_presence(integer,text,bigint,bigint,bigint,bigint,text)
    FROM PUBLIC, "core", "policy", "executor", "verifier", "audit"
-- statement
GRANT EXECUTE ON FUNCTION nucleo_lab.verify_presence(integer,text,bigint,bigint,bigint,bigint,text)
    TO "policy"
