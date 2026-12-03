<!-- Transcripción del texto del Google Doc 1TnwrW1qckvAo9GCcdxom5GpDoLGkK450PdiGwpyV0Bw; revisión AHj4eMQP69DEwisPJexHJxmbPaMJJe3nnOSR8Qs0kXoTv_gja6qqlZWtlvOyjQWdWB_VPHYHedQwv-p2bDz9HfR8TqKgycFDcr0iTnh5OPDR; se normalizaron saltos verticales a LF y marcadores de bloque visuales. Sin alterar afirmaciones; consultar contraste GPT separado. No es el Markdown binario original. -->

CTX-II-GEMINI-DISENO-TELEGRAM-R02 — Diseño del Resumen Operativo y Canal Telegram
Agente: Gemini · Rol: Arquitectura de experiencia operativa y diseño de notificaciones
Fecha de emisión: 2026-12-03 · Orden de trabajo: R02
Alcance: Propuesta de diseño del digest y canal de Telegram para Contexto II (El Núcleo), basada en la inspección estática de commits/3f7308c/adapters/telegram.py y docs/SEMANA-3.md. Solo diseño y recomendación de piloto; sin ejecución de bots, sin conexión a Telegram y sin solicitud de credenciales o gastos.


1. Diagnóstico del Estado Actual en 3f7308c
A partir de commits/3f7308c/adapters/telegram.py:

Comandos implementados: /status, /digest y /pending.
Comportamiento actual de /status y /digest: Ejecutan expire_due(), consultan counts = await self.queue.digest() y envían un conteo plano por estado de ApprovalState (PENDING, APPROVED, REJECTED, EXPIRED, SUPERSEDED, CONSUMED).
Limitaciones detectadas en la implementación de laboratorio:
Ausencia de contexto operativo: El digest actual solo muestra contadores numéricos por estado; no incluye consumo presupuestal (mensual, por tarea, exposición), bloqueos activos (BLOCKED/PAUSED), ni antigüedad de solicitudes PENDING próximas a vencer (TTL 24 h / 72 h).
Estado de envío volátil en RAM: self.sent se almacena en memoria del proceso (set[tuple[UUID, str]]). Si el contenedor o servicio se reinicia, self.sent se pierde y se reenvían todas las aprobaciones pendientes.
Sin programación diaria ni control de silencio: Solo responde a sondeo (getUpdates) bajo demanda; carece de ventana horaria diaria, política de días sin novedades y deduplicación persistente de resúmenes.


2. Arquitectura Propuesta del Digest y UX en Telegram
2.1. Modalidad: Híbrido (Digest Diario Programado + Consulta Bajo Demanda)
Digest Diario Automático (Push): Un único resumen consolidado al día para visibilidad ejecutiva sin fatiga de alertas.
Alertas Inmediatas (Push Crítico): Reservadas exclusivamente para:
Nuevas solicitudes en WAITING_APPROVAL (con botones Aprobar / Rechazar firmados por HMAC).
Activación de estado PAUSED, BLOCKED o falla de integridad (Conflict en payload_hash).
Comandos Bajo Demanda (Pull):
/digest: Resumen completo del día en curso (mismo formato que el reporte diario, calculado al instante).
/pending: Reenvío explícito de tarjetas de aprobación PENDING con botones activos.
/budget: Desglose rápido de saldo disponible, comprometido (held), en exposición (exposure) y confirmado (confirmed).
/health: Estado de conectividad con PostgreSQL, última secuencia de decision_log y estado de mandates.paused.
2.2. Horario y Zona Horaria
Zona horaria oficial: America/Mexico_City (CST/UTC-6, alineada con la operación de Alan).
Horario recomendado del Digest Diario: 08:30 AM hora local (America/Mexico_City), de lunes a sábado (con opción de modo silencioso dominical salvo alertas P1/aprobaciones urgentes).
Ventana de recordatorio de expiración: Alerta preventiva 2 horas antes del vencimiento del TTL (a las 22 h en reservas de presupuesto de 24 h; a las 70 h en reservas de proyecto de 72 h).
2.3. Estructura UX del Mensaje (Escaneable en < 15 segundos)
El mensaje debe usar texto estructurado limpio, sin muros de texto, respetando el límite de 4,000 caracteres UTF-16 de Telegram y evitando exponer payloads sensibles completos en el resumen:

Encabezado: Entorno (LAB o PROD), fecha local y estado global del sistema (ACTIVO / PAUSADO).
Semáforo Presupuestal (MXN): Disponible / Confirmado / Retenido (held) / Exposición activa (exposure), con porcentaje del techo mensual (300.00 MXN).
Cola de Aprobaciones (ApprovalQueue): Pendientes actuales (con tiempo restante de TTL) + resoluciones últimas 24 h (APPROVED, REJECTED, EXPIRED, CONSUMED).
Actividad de Tareas (FSM): Completadas (ACCEPTED), en curso (RUNNING/VERIFYING) y bloqueadas (BLOCKED/RECONCILING).
Integridad y Auditoría: Último log_seq de decision_log, prefijo de entry_hash (8 caracteres) y estado de anclajes (git / gist).


3. Ejemplo de Digest con Datos Ficticios
📊 CONTEXTO II [LAB] — Resumen Diario
📅 Jue 03 Dic 2026 · 08:30 CST (America/Mexico_City)
🟢 Estado del Núcleo: OPERATIVO (Mandato v1 · Política v1)

💰 PRESUPUESTO (Ciclo Dic 2026)
• Disponible: $214.50 MXN (71.5%)
• Confirmado: $45.50 / $300.00 MXN
• Retenido (held): $25.00 MXN
• Exposición activa: $15.00 / $100.00 MXN

🔐 COLA DE APROBACIONES
• Pendientes (1):
  1) ID ...8f4a | Tipo: PRESUPUESTO ($65.00 MXN)
     Motivo: Supera límite por tarea ($50.00 MXN)
     Vence en: 04h 15m (12:45 CST) -> Usa /pending
• Últimas 24h: 2 Aprobadas · 0 Rechazadas · 0 Expiradas · 2 Consumidas

⚙️ TAREAS (Últimas 24h)
• Aceptadas: 4 | En ejecución: 1 | Bloqueadas: 0

🛡️ AUDITORÍA
• Último asiento: #142 (hash: a94f1c02...)
• Anclajes externos: Git ✅ | Gist ✅


4. Reglas Operativas: Privacidad, Días sin Novedades, Duplicados y Fallos
4.1. Privacidad y Seguridad
Chat privado estricto: Mantener la validación existente en Gateway.authorized() (chat.type == "private", sender.id == NUCLEO_TELEGRAM_USER_ID, is_bot is not True).
Cero secretos o payloads extensos en el digest: Nunca incluir tokens, rutas internas de servidor, cadenas de conexión ni el JSON completo de tareas en el resumen periódico. Mostrar únicamente identificadores truncados (últimos 4–6 caracteres del UUID), montos en MXN y códigos de reserva (P1–P6 o límite presupuestal).
Integridad de botones: Conservar la firma HMAC-SHA256 vinculada a (user_id, decision, approval_id, payload_hash) para evitar manipulación o reutilización tras cambio de versión de mandato/política.
4.2. Política para Días sin Novedades ("Heartbeat Silencioso")
Si en las últimas 24 horas hubo 0 tareas nuevas, 0 aprobaciones pendientes, 0 cambios presupuestales y estado OPERATIVO, evitar el reporte extenso y enviar un latido compacto de 2 líneas a las 08:30 CST para confirmar que el bot y PostgreSQL siguen vivos sin generar ruido:

🟢 CONTEXTO II [LAB] · 03 Dic 08:30 CST — Sin novedades en las últimas 24h.
Disponible: $214.50 MXN | Pendientes: 0 | Log #142 (OK)
4.3. Prevención de Duplicados (Idempotencia de Entrega)
Problema actual: self.sent en memoria se borra al reiniciar el proceso.
Solución propuesta: Persistir en PostgreSQL (tabla nucleo_lab.telegram_deliveries o columna notified_at / digest_date con restricción UNIQUE):
Para aprobaciones: Clave única (approval_id, payload_hash, notification_kind) con ventana de enfriamiento (cooldown) mínima de 60 minutos antes de permitir un recordatorio de vencimiento.
Para el digest diario: Clave única (digest_date_local, scope) en America/Mexico_City. Antes de enviar el digest de las 08:30 CST, el worker ejecuta un INSERT ... ON CONFLICT DO NOTHING; si ya existe registro para esa fecha local, omite el envío.
4.4. Manejo de Fallos de Entrega y Resiliencia
Caída o timeout de API de Telegram (httpx.TransportError, HTTP 429, 5xx):
Respetar Retry-After en respuestas HTTP 429 y aplicar backoff exponencial con jitter (2 s, 4 s, 8 s, máximo 60 s) hasta 5 reintentos antes de posponer al siguiente ciclo.
Marcar la entrega como confirmada en PostgreSQL únicamente después de recibir {"ok": true} de sendMessage.
Caída de PostgreSQL:
El gateway entra en modo de espera pasiva con reconexión exponencial al pool (asyncpg) sin emitir mensajes vacíos o erróneos a Telegram. Al restablecerse PostgreSQL, consulta telegram_deliveries para enviar solo digests vencidos dentro de una ventana de tolerancia (ej. si la caída ocurrió a las 08:30 y se recupera antes de las 11:00 CST, envía el digest con etiqueta [Recuperado]; si pasa de esa ventana, lo omite para no confundir con el ciclo siguiente).


5. Recomendación de Piloto (Sin Implementar)
Se recomienda ejecutar un piloto controlado de 7 días en entorno lab bajo las siguientes condiciones:

Alcance: Solo lectura de métricas de nucleo_lab + envío de 1 digest diario a las 08:30 CST (America/Mexico_City) y comandos /digest, /pending, /budget con datos sintéticos de laboratorio.
Criterios de éxito del piloto:
7/7 digests entregados dentro de ±2 minutos de las 08:30 CST.
0 mensajes duplicados tras simular 2 reinicios forzados del contenedor del gateway.
0 fugas de datos sensibles o payloads > 4,000 caracteres UTF-16.
Acción requerida para Alan: Ninguna por el momento. No se requiere autorizar conexión productiva, gastos ni credenciales hasta validar la tabla de deduplicación en laboratorio y aprobar el cierre de la auditoría R02.
