# Semana 3 — Approval Queue y Telegram (laboratorio)
Fecha: 2026-12-02. Responsable: GPT, sustitución temporal de Codex expresamente autorizada por Alan. Base: 4f027796. Estado: CI exitoso para `baaab11`; aprobación, rechazo, expiración simulada y persistencia tras reinicio del bot verificadas mediante transcripciones aportadas por Alan en laboratorio aislado. Auditoría independiente de seguridad pendiente; no desplegado en producción.

## Alcance implementado
- Creación PENDING conserva el intake y PostgresStore.submit, la clave idempotente y el outbox existentes.
- Nueva migración 0002: función SQL restringida a policy, estado y decisión atómicos, valida hash SHA-256 de los bytes y JSON almacenado, bloquea concurrencia, revisa pausa y versiones antes de aprobar, registra decisión o caducidad en cadena de auditoría existente. Revoca inserción directa de policy en approval_decisions; no concede escritura general a otros roles.
- ApprovalQueue: lectura, pendientes, decisión, vencimiento, digest del día.
- Telegram: adaptador HTTPX (dependencia existente), consulta de cola durable, envío de botones HMAC vinculados al ID y hash completo, autorización de usuario y chat privado, rechazo de botones manipulados, /status, /digest y /pending. Sin truncar payload en una aprobación. No se configura token ni se conecta durante importación o pruebas.
- Pruebas de integración PostgreSQL y unitarias con transportes simulados; CI existente recoge ambas.

## Límites y asuntos pendientes
- APPROVED registra una decisión humana, **no** crea tareas ni concede autorización de ejecución/gasto, ni modifica presupuesto. Falta el contrato normativo de reanudación y publicación de approval.decided antes de conectar al orquestador.
- Se conservan los TTL existentes: PRESUPUESTO 24 h, PROYECTO 72 h. El protocolo de ausencia de roles.md requiere señal confiable de ausencia de Alan y reglas de conciliación; no se inventan. SUPERSEDED se conserva sin transición nueva.
- /digest resume el día en America/Mexico_City; envío programado automático pendiente de horario/mandato. Caducidad por llamada de mantenimiento o al intentar decidir; no daemon automático instalado.
- La entrega de notificaciones se deduplica en memoria durante una sesión. Reinicio puede reenviar; las decisiones son idempotentes en base de datos. No es garantía de entrega exactamente una vez.
- Usuario Telegram autorizado configurado por Alan; policy sigue siendo servicio de confianza. Antes de conexión real: confirmar identidad, privacidad de payloads, secreto y límites, auditoría independiente y mandato de transmisión. Nunca enviar datos NASAKI reales sin aprobación.
- No habilitar motores reales, bot ni migración sobre servidor operativo por este commit.

## Validación
CI usa entorno PostgreSQL efímero. Comandos existentes: uv run --locked ruff check ., uv run --locked mypy --strict ., uv run --locked pytest tests/unit, uv run --locked pytest tests/integration, uv run --locked pytest tests/acceptance. No declarar verde hasta obtener resultado.

## Operación futura (solo autorización separada)
Gateway ejecutable: python -m adapters.telegram_approval --connect. Requiere perfil lab, secreto policy, archivos telegram-token y telegram-callback-key (mínimo 32 bytes), NUCLEO_TELEGRAM_USER_ID. No publicar secretos. Para operar sin Telegram, llamar ApprovalQueue desde proceso policy de laboratorio. No se activa en Docker Compose automáticamente.

## Evidencia de primera aprobación — 02 de diciembre de 2026

**Fuente:** transcripciones de terminal y respuesta Telegram aportadas por Alan. No se accedió directamente al servidor ni a la cuenta Telegram desde GPT.

- GitHub Actions: [CI completo exitoso del commit baaab11](https://github.com/mrrobot404404/Contexto-II-Nucleo/actions/runs/46979143951).
- Entorno independiente `nucleo-telegram-lab`: PostgreSQL healthy, migración exitosa (exit 0), API en puerto local separado; clon del commit `baaab11`.
- Solicitud ficticia de presupuesto por 5,001 centavos MXN: HTTP 202, reserva PRESUPUESTO, ID `b5ce279e-b120-5876-b1c2-20e4b8397a91`.
- Telegram `/status`: PENDING 0, APPROVED 1, REJECTED 0, EXPIRED 0, SUPERSEDED 0.
- PostgreSQL: una fila resultante del JOIN de approval_requests y approval_decisions; estado APPROVED, decisión APPROVED, actor telegram:[ID omitido], `decided_at` 2026-12-02 22:48:36.250984+00, `hash_valido = t` (igualdad entre los hashes registrados; no recálculo independiente).
- La prueba registra una decisión, no un gasto ni una ejecución. No se publican tokens ni identificadores personales. Bot detenido según retorno al prompt; no acreditado como servicio continuo.

**Pendientes tras primera aprobación:** rechazo manual, expiración manual y reinicio/persistencia (cerrados en la siguiente sección); verificación independiente de cadena de auditoría, revisión de seguridad, digest programado, reanudación normativa y despliegue productivo.

## Cierre de pruebas funcionales manuales — 2026-12-02

Fuente: mensajes de Telegram y transcripciones de terminal aportados por Alan. Código de laboratorio: baaab11. Reinicio del bot en segundo plano mediante docker run -d, con identificador de contenedor devuelto. Sin comprobación independiente de uptime ni reinicio del servidor/BD.

Resultado de Telegram /status:
```text
PENDING: 0
APPROVED: 1
REJECTED: 1
EXPIRED: 1
SUPERSEDED: 0
```
Consulta ejecutada por Alan en la base independiente:
```sql
SELECT r.estado,d.decision,(r.payload_hash=d.payload_hash) AS hash_valido
FROM nucleo_lab.approval_requests r
LEFT JOIN nucleo_lab.approval_decisions d USING (approval_id)
ORDER BY r.estado;
```
Salida aportada:
```text
  estado  | decision | hash_valido
----------+----------+-------------
 APPROVED | APPROVED | t
 EXPIRED  |          |
 REJECTED | REJECTED | t
(3 rows)
```

DICTAMEN funcional: satisfechos los casos observados. La caducidad es simulada por ajuste de expires_at, no espera natural de 24 h; no se recibió aquí la salida del UPDATE. Persistencia demostrada a través del reinicio del proceso bot, no del servidor o PostgreSQL. Igualdad de hashes persistidos, no recálculo independiente del payload. La fila EXPIRED carece de decisión humana, conforme al resultado esperado. No es certificación de seguridad ni autorización productiva.

Pendientes: auditoría Claude, verificación de integridad de cadena de esta ejecución, pruebas de operación continua, contrato de reanudación, TTL de contingencia, digest automático. Bot iniciado en segundo plano; no se acredita servicio permanente. No registrar secretos ni identificadores personales.
