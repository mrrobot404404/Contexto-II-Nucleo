# Semana 3 — reanudación post-aprobación (laboratorio)
Encargo de Alan del 2026-12-02. Implementación y aceptación automatizada COMPLETADAS EN LABORATORIO. CI exitoso; auditoría independiente y prueba del nuevo flujo en Bala Server pendientes.

- El intake histórico guarda solicitudes sin crear tarea. El trabajador de reanudación materializa WAITING_APPROVAL únicamente a partir del original conservado y su decisión. Si la aprobación no contiene una acción explícita, no inventa una. La extensión de laboratorio `event.payload.resume_action` admite exclusivamente `lab.record` con payload exacto y costo de la solicitud. Las aprobaciones anteriores sin esta extensión se invalidan hacia CORRECTING; no desplegar el trabajador sobre colas existentes sin revisar.
- Verifica hash canónico del original, decisión, copia actual, candidato cuando existe, identidad y versiones activas; las discrepancias van a CORRECTING. Si la evidencia original no es fiable, se invalida sin construir una tarea a partir de datos corruptos.
- Reserva mediante PostgresBudget.reservar en la misma conexión/transacción. No cambia topes de $50 por tarea, $300 mensuales ni $100 exposición. Aprobación humana no amplía presupuesto. Insuficiencia: BLOCKED/INSUFFICIENT_BUDGET, aviso durable; la aprobación no se reutiliza.
- Bloqueo SELECT FOR UPDATE y consumo CONSUMED atómico con READY, retención, acción AUTHORIZED, autorización y log. No llamada a Bala. UUID determinista, rollback completo e idempotencia. La identidad policy no puede autorizar una acción ligada a aprobación no consumida.
- approval.decided se publica en outbox al resolver decisión nueva. El trabajador consulta la cola durable; no presupone transporte externo.
- Ausencia: nueva instrucción explícita de Alan congela el reloj de aprobación tras 24 h sin presencia. No congela deadline de tarea. Se reanuda al recibir mensaje Telegram privado autorizado y reciente (ventana 5 min, marca monotónica; /present). Una decisión humana nueva dentro de la ventana activa también actualiza la presencia; un callback repetido no la actualiza. Una aprobación ya vencida antes del inicio de congelación no revive. Mientras ausente no se consumen decisiones. La migración inicializa el reloj con hora de instalación, no acredita presencia histórica. El protocolo anterior de roles.md decía expirar tras 24 h; esta implementación de laboratorio requiere reconciliación normativa del documento por Alan/DeepSeek.
- Los avisos de fallo se almacenan de modo durable y Telegram los envía si está conectado; reintento tras fallo de red, posible duplicado de notificación, no duplicado de acción.
- El trabajador se habilita expresamente con `python -m adapters.postgres_resume --lab-resume [--once]`; no está en Compose ni se despliega automáticamente. Orchestrator admite puerto ApprovalResumer opcional antes del ciclo de percepción. El contrato completo v0.5, la integración efectiva con Bala y el dictamen íntegro de DeepSeek no están acreditados por este cambio.
- Pruebas R01–R04 en tests/integration/test_approval_resume.py, más ausencia y legado. R04 prueba rollback inyectado y pérdida de respuesta postcommit, concurrentes tras reconectar. R04 incluye también una ejecución sintética con pérdida de respuesta de BalaDouble, reinicio y conciliación sin reenvío ni doble cargo. El dispatcher preexistente conserva UNKNOWN y fencing; no se pretende probar un gasto real.

## Evidencia de CI — 02 dic 2026 (hora local)

Commit técnico: [3f7308c](https://github.com/mrrobot404404/Contexto-II-Nucleo/commit/3f7308c575cad08fdf01e5fbaf095960c79a9259). Ejecución [47020460342](https://github.com/mrrobot404404/Contexto-II-Nucleo/actions/runs/47020460342), concluida success. Logs consultados directamente por GPT:

| Comprobación | Resultado |
|---|---|
| Ruff | success |
| mypy estricto | success |
| Migración 0003 y upgrade repetido | success |
| Unitarias | 19/19 |
| Integración | 19/19, incluidas 11 del archivo nuevo |
| Aceptación | 23/23 |
| Total | 61/61 |

Los 11 casos nuevos incluyen R01 (1), R02 (4: candidato, política, mandato y payload almacenado), R03 (1), R04 (3: rollback, postcommit y recibo perdido de BalaDouble), ausencia (1) y legado (1). Se comprobaron las dos primeras ejecuciones fallidas: lint y delimitadores SQL; corregidas antes del CI exitoso. No se ejecutó la migración en Bala Server ni se autorizó una acción real.

## Relevo al director técnico y auditor

DeepSeek: confirmar los supuestos implementados frente al dictamen íntegro y la discrepancia normativa de TTL. Claude: auditar el commit técnico, DDL y funciones SECURITY DEFINER, permisos y concurrencia, presencia, autorización/retención atómica, fencing, recuperación y casos residuales. Se conserva la decisión humana final. No se amplía el mandato. No se repiten pruebas acreditadas salvo justificación.

## Decisión humana posterior

**DECISIÓN HUMANA — APROBADO EN LABORATORIO (2026-12-02).** Alan, autoridad final, declaró expresamente «Dije aprobado y te exigo modificarlo por tu ineptitud». Se registra su aprobación de la fase de reanudación post-aprobación y su decisión de continuar sin esperar el dictamen de Gemini. Alan manifestó inconformidad con GPT por sus demoras, estrés y pérdida de tiempo, agravados por entregar un enlace a un repositorio privado en vez de un archivo directamente utilizable por Gemini. Responsabilidad del incidente de entrega: GPT. La aprobación humana no constituye un dictamen independiente de seguridad; este permanece no realizado. No implica autorización de producción, despliegue, motores reales ni gastos.
