<!-- Transcripción del texto del Google Doc 15pqZ2-2mkkZQNMBTHejk_qXUUKLYHj_hbuDJ6jGEMnM; revisión AHj4eMRSa4jHcTPOGenVcanKvztLvXgslt2xcoksUe-771x11gpf4wm_UQG8kGuJHC8LglCWyJz4_uGyfT9T9g9IKrKKwcAqSNvHoChnewjg; se normalizaron saltos verticales a LF y marcadores de bloque visuales. Sin alterar afirmaciones; consultar contraste GPT separado. No es el Markdown binario original. -->

CTX-II-GEMINI-AUDITORIA-R02 — Auditoría Independiente (Commits baaab11 vs. 3f7308c)
Agente: Gemini · Rol: Auditor documental y revisor técnico independiente
Fecha de emisión: 2026-12-03 · Orden de trabajo: R02
Alcance: Análisis estático y documental de los árboles reconstruidos commits/baaab11/ (83 archivos) y commits/3f7308c/ (90 archivos) contenidos en CTX-II-GEMINI-AUDITORIA-R02.zip, más contraste con el estado reportado en LEEME-GEMINI.md. Sin despliegue, sin modificación del repositorio ni ejecución de motores reales.


1. Limitación de Acceso y Naturaleza de la Evidencia
Bloqueo técnico de descompresión directa: La API de Google Drive (drive:read_file_content) rechaza la descarga binaria directa de application/zip (unsupported mime type), pero el motor de indexación semántica (context_service_agent:get_context) indexó el contenido interno del archivo CTX-II-GEMINI-AUDITORIA-R02.zip, permitiendo inspeccionar LEEME-GEMINI.md, manifiestos, migraciones SQL/Python, esquemas JSON, adaptadores, núcleo y pruebas.
Separación estricta de evidencia:
Análisis estático verificado (propio): Lectura directa de los fragmentos de commits/baaab11/ y commits/3f7308c/ extraídos del paquete.
CI y ejecución externa (reportado, no ejecutado por Gemini):
baaab11: CI success (run 46979143951: 19 unitarias + 8 integración + 23 aceptación según relevo de dot).
3f7308c: CI success (run 47020460342: 19 unitarias + 19 integración + 23 aceptación según relevo de dot).
PR #4 de dot (13279ffc13ed58f2b997e3642aa9b2df00bccfa7, run 47093702038 success) y main (542bd39258b68758a968044bbaacc396d0a9ba7d) quedan fuera del objetivo de auditoría de 3f7308c.
Aprobación humana de laboratorio: Registrada posteriormente para la fase de reanudación en laboratorio; no equivale a aprobación de producción ni sustituye una auditoría independiente.


2. Resumen Ejecutivo y Dictamen P0–P3
ID
Severidad
Hallazgo original atribuido a Claude
Estado en 3f7308c
Dictamen Gemini R02
H-01
P1 (Alto)
Separación insuficiente de privilegios de policy (inserción directa en approval_decisions / elevación de privilegios).
Mitigado parcialmente en DDL; cerrado condicional en laboratorio, ABIERTO para producción.
Se revoca INSERT directo de policy sobre nucleo_lab.approval_decisions y se encapsula en nucleo_lab.resolve_approval(...) SECURITY DEFINER con SET search_path = pg_catalog, nucleo_lab y GRANT EXECUTE ... TO "policy". Sin embargo, la identidad policy sigue siendo el único ejecutor autorizado de la función (sin separación criptográfica o de sesión entre el proceso policy y el gateway humano), y el runtime de laboratorio usa un emisor de confianza (TODO(v0.5)). No se cierra P1 para producción solo por CI verde.
H-02
P2 (Medio-Alto)
Recuperación de gateway tras caída de PostgreSQL y estados residuales en la cola de aprobación.
Corregido en el flujo de notificaciones y cola de laboratorio; pendiente verificación de borde en gateway.
En 3f7308c, Gateway.notify() depura self.sent contra los elementos activos (self.sent.intersection_update(active)), Gateway.run() envuelve el bucle con asyncpg.create_pool y reintentos, y resolve_approval valida r.estado <> 'PENDING' devolviendo el estado idempotente o CONFLICT. Persiste el riesgo de duplicación de mensajes salientes en Telegram si el proceso del gateway cae después de sendMessage y antes de registrar self.sent en memoria (estado volátil en RAM).
H-03
P3 (Medio-Bajo)
Trazabilidad de estados PAUSED y STALE durante resolución de aprobaciones.
Corregido a nivel de retorno SQL y estado de aprobación; trazabilidad parcial en decision_log.
0002_approval_queue.sql verifica mandates.paused (retorna 'PAUSED') y compara policy_version y mandate_version contra max(version) (retorna 'STALE'). No obstante, cuando retorna 'PAUSED' o 'STALE', la función realiza un RETURN temprano sin insertar un evento en nucleo_lab.decision_log ni cambiar el estado en approval_requests (permanece PENDING). La trazabilidad queda en el valor de retorno de la RPC, no en la cadena hash inmutable.


3. Análisis Técnico Detallado por Componente
3.1. Privilegios de policy y SQL SECURITY DEFINER (Hallazgo P1)
Ubicación verificada:
commits/3f7308c/migrations/versions/0002_approval_queue.py (líneas 1–28)
commits/3f7308c/migrations/versions/0002_approval_queue.sql (bloque REVOKE INSERT y definición de nucleo_lab.resolve_approval)
commits/3f7308c/config/permissions.yaml (líneas 1–6)
Evidencia estática:
En 0002_approval_queue.sql se ejecuta explícitamente:
REVOKE INSERT ON nucleo_lab.approval_decisions FROM "policy"
CREATE FUNCTION nucleo_lab.resolve_approval(p_id uuid, p_hash text, p_payload text, p_decision text, p_actor text) RETURNS text LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, nucleo_lab
REVOKE ALL ON FUNCTION nucleo_lab.resolve_approval(...) FROM PUBLIC
GRANT EXECUTE ON FUNCTION nucleo_lab.resolve_approval(...) TO "policy"
La función valida que p_decision IN ('APPROVED', 'REJECTED', 'EXPIRED'), exige que p_decision = 'EXPIRED' provenga exclusivamente de p_actor = 'system:expiry', adquiere bloqueos asesores compartidos (pg_advisory_xact_lock_shared(80211) y 80212), bloquea la fila con SELECT ... FOR UPDATE, verifica el hash SHA-256 tanto del parámetro p_hash como del convert_to(p_payload, 'UTF8') y la igualdad semántica p_payload::jsonb, y encadena la resolución en nucleo_lab.decision_log bajo pg_advisory_xact_lock(80213).
Brechas remanentes (por qué P1 no se cierra para producción):
p_actor sigue siendo un parámetro text libre (length(p_actor) BETWEEN 1 AND 128) pasado por el llamador conectado como rol "policy". No existe verificación criptográfica de firma del operador humano dentro de PostgreSQL; si el proceso con credenciales policy es comprometido, puede invocar resolve_approval suplantando p_actor = 'telegram:<user_id>'.
config/permissions.yaml conserva # Configuración de laboratorio. TODO(v0.5): cargar el catálogo autorizado. y 0001_nucleo_lab.py mantiene # TODO(v0.5): contrastar claves y columnas con el DDL consolidado completo.
3.2. Recuperación tras Caída de PostgreSQL y Estados Residuales (Hallazgo P2)
Ubicación verificada:
commits/3f7308c/adapters/telegram.py (métodos Gateway.notify, Gateway.handle, run)
commits/3f7308c/tests/acceptance/test_restart.py (test_t16_reinicio_claim_y_exposicion, test_t16_reinicio_recibo_y_confirmacion, test_t16_reinicio_presupuesto)
Evidencia estática:
Gateway.notify() ejecuta await self.queue.expire_due() y consulta pending = await self.queue.pending(), sincronizando su conjunto en memoria self.sent.intersection_update(active).
Si item.checked_payload() lanza Conflict (integridad inválida), envía aviso sin botones (Solicitud {item.id}: integridad inválida. Sin botones.) y marca la identidad en self.sent.
Si el texto excede 4000 unidades UTF-16 (len(text.encode("utf-16-le")) // 2 > 4000), evita truncar el payload y ordena revisión local sin botones.
Las pruebas de aceptación test_restart.py cubren inyección de fallos antes y después de commit en event_inbox, effect_receipts, budget_accounts y budget_entries.
Riesgo residual:
self.sent reside únicamente en memoria del proceso Gateway. Ante un reinicio del proceso Telegram o reconexión de pool tras caída de PostgreSQL, self.sent inicia vacío y reenvía todas las solicitudes que sigan en PENDING. Aunque el botón sigue siendo idempotente por callback_data firmado con HMAC-SHA256 (v1:{user_id}:{code}:{item.id.hex}:{item.payload_hash}), el usuario recibe notificaciones duplicadas tras cada reinicio.
3.3. Trazabilidad de PAUSED y STALE (Hallazgo P3)
Ubicación verificada:
commits/3f7308c/migrations/versions/0002_approval_queue.sql (bloque IF target = 'APPROVED' THEN ...)
commits/3f7308c/core/approval.py (ApprovalState)
Evidencia estática:
core/approval.py incorpora en 3f7308c el nuevo estado CONSUMED = "CONSUMED" (ausente en baaab11, donde solo existían PENDING, APPROVED, REJECTED, EXPIRED, SUPERSEDED).
0002_approval_queue.sql evalúa:
Si COALESCE(bool_or(paused), TRUE) en nucleo_lab.mandates es verdadero -> RETURN 'PAUSED'.
Si r.payload #>> '{event,policy_version}' difiere de max(version) en policy_versions o mandate_version difiere de max(version) en mandates -> RETURN 'STALE'.
Brecha de trazabilidad:
Ambos retornos (PAUSED y STALE) abortan antes de INSERT INTO nucleo_lab.decision_log y antes de actualizar approval_requests. En consecuencia, un intento de aprobación rechazado por sistema pausado o mandato obsoleto no deja registro forense en la cadena hash de auditoría (decision_log), y la solicitud permanece en PENDING hasta que venza su TTL (24 h para PRESUPUESTO, 72 h para PROYECTO).
3.4. FSM, Reanudación, Presupuesto, Hash/Mandato, Idempotencia, Concurrencia y Rollback
FSM y Reanudación (commits/3f7308c/config/lab.py, 0003_approval_resume.py, schemas/event-bus.schema.json):
En baaab11/config/lab.py, State.WAITING_APPROVAL no tenía transiciones salientes definidas en LAB_TRANSITIONS.
En 3f7308c/config/lab.py, se añade State.WAITING_APPROVAL: frozenset({State.READY, State.CORRECTING, State.BLOCKED}), habilitando la reanudación tras aprobación o rechazo.
schemas/event-bus.schema.json añade resume_action opcional en task.created (restringido en laboratorio a capability: "lab.record" y message de 1 a 500 caracteres).
Presupuesto (commits/3f7308c/core/budget.py):
Aritmética entera en centavos de MXN (MONTH_LIMIT = 30_000, TASK_LIMIT = 5_000, EXPOSURE_LIMIT = 10_000). Validación estricta type(value) is not int or value < 0.
Concurrencia y Fencing:
Uso consistente de bloqueos asesores transaccionales (80211, 80212 compartidos en resolve_approval; 80213 exclusivo en cadena de decision_log; 80214 exclusivo en Checkpoints.replicate) más SELECT ... FOR UPDATE en approval_requests.
Rollback (0002_approval_queue.py, 0003_approval_resume.py):
0002_approval_queue.py bloquea downgrade() si existen registros con resolved_at IS NOT NULL.
0003_approval_resume.py bloquea cualquier downgrade() lanzando RuntimeError("Reversión destructiva no autorizada; usar respaldo y conciliación").


4. Evidencia Faltante y Pendientes Bloqueantes para Producción
Artefactos originales ausentes en el paquete: No existen archivos CLAUDE-REV* ni TELEGRAM-REV*, ni el código fuente de Bala (B04), ni los manifiestos originales v0.6/v0.7/v0.7.1 (B03).
Contratos pendientes (TODO(v0.5) y TODO(Bala)):
Sustitución de LAB_TRANSITIONS por la matriz normativa completa v0.5.
Cotejo del DDL de laboratorio (21 tablas) contra el DDL consolidado v0.5.
Confirmación de garantías de fencing e idempotencia en el receptor Bala entre el claim en PostgreSQL y el envío HTTP.
Separación criptográfica de actor humano: Vincular la firma HMAC o prueba de origen de Telegram directamente a la verificación en base de datos para cerrar definitivamente P1 antes de salir de laboratorio.


5. Decisiones y Acción Requerida para Alan
Estado de autorización: El commit 3f7308c es apto exclusivamente para pruebas de laboratorio (nucleo_lab). No autorizar despliegue a producción mientras permanezcan abiertos TODO(v0.5), TODO(Bala) y la emisión de actor no firmada en resolve_approval.
Acción sugerida para Alan: Ninguna acción inmediata sobre el repositorio en esta ronda; mantener bloqueado el paso a producción hasta recibir la matriz v0.5 y el contrato de recepción de Bala.
