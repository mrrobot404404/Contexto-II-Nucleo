# Estado técnico e índice de evidencias — 2026-12-02
Emisor: GPT. Alcance: consolidación documental autorizada por Alan. Sin ejecución técnica en servidores.

## Etiquetas
COMPROBADO: cotejo directo con fuente identificada (si es una transcripción, solo acredita lo que muestra, no ejecución propia). REPORTADO: afirmación del emisor indicado. NO VERIFICADO: evidencia ausente o no cotejada. PROPUESTA: no decisión. AUTORIZADO: decisión humana identificable.

## Núcleo
- COMPROBADO: árbol Git de main en c5e9386afb8d134ea7ac69fa18ea8618bf1d38b9. README, core/fsm.py, core/approval.py, core/budget.py, core/reservas.py, adapters/llm_router.py, adapters/bala_http.py, adapters/postgres_execution.py, adapters/checkpoints.py, migraciones y suites de pruebas presentes.
- COMPROBADO: CI exitoso para b8ebbb8, 40f4ec6 y c5e9386. Último run histórico: https://github.com/mrrobot404404/Contexto-II-Nucleo/actions/runs/46972939791. REPORTADO en R01: 45 pruebas; conteo no cotejado.
- COMPROBADO: ApprovalState contiene PENDING, APPROVED, REJECTED, EXPIRED, SUPERSEDED; TTL inicial de presupuesto 24 h y proyecto 72 h. README describe approval_requests y approval_decisions, con decisión/vencimiento pendientes de semana 3.
- COMPROBADO: OllamaProvider y LLMRouter existen; no acredita inferencia operativa. Telegram no localizado en árbol revisado.
- REPORTADO (consola previa, 2026-12-01): Docker Compose API y PostgreSQL iniciados, PostgreSQL healthy, migración inicial exitosa. Rutas POST /tareas, POST /admin/kill-switch, POST /admin/checkpoint, GET /admin/digest. Prueba /health retornó 404. Configuración efectiva de puertos y equivalencia entre instalación y commit pendientes de cotejo. No publicar endpoints privados ni secretos.

## Bala
- REPORTADO (instalación local del 1 dic y auditoría Claude): v0.7.1 instalado en laboratorio, 29/29 pruebas locales, demostración sintética de fallback de dos nodos, sin activación de servicios. Payload SHA-256 f4be84639eb59189f5790534d4d03d8c8652f34e03f8c5eddc69785ab090b042.
- COMPROBADO (transcripción PowerShell aportada 2 dic, archivo Texto pegado(20261202-001618).txt, líneas 4–36): exportación de expediente con fin visible y prueba aislada 9/9 escenarios, 2/2 hashes de fuentes. Nueve escenarios: inferencia y fallback simulados; credencial inválida rechazada; solicitud sin grant rechazada; salida de modelo rechazada aun con grant sintético coincidente; llamadas denegadas sin recibos; lab.noop autorizado por fixture y coste cero; recuperación de recibo tras reapertura; duplicado retorna mismo recibo; exactamente un recibo sintético. Base temporal eliminada según salida.
- Límite literal de la prueba: simulated inference + local receiver only; grant is a test fixture, not Nucleo authorization; no production integration.
- COMPROBADO (misma transcripción, líneas 37–181): intento posterior de prueba integral PostgreSQL se pegó en orden incorrecto y terminó en ParserError. NO VERIFICADO: resultado final de una ejecución posterior exitosa. No confundir con 9/9.
- Véase [dictamen de Claude](auditorias/CLAUDE-BALA-V071.md).

## Registro de pendientes
| ID | Pendiente | Evidencia de cierre requerida |
|---|---|---|
| A01 | Approval Queue completa | pruebas de decisión, expiración, carrera, reintento y auditoría |
| A02 | Telegram | contrato, simulación de botones y digest; autorización separada para conexión |
| B01 | P1 presupuesto global de hilos | prueba bajo carga sostenida, incluidos trabajos después de timeout |
| B02 | P1 UTF-8 | exportación fiel y hashes verificables |
| B03 | P2 v0.6 y rollback | manifiesto original y prueba aislada de reversión |
| B04 | Integración Núcleo–Bala | contrato, fencing, idempotencia y prueba integral acreditada |
| N01 | FF-01 a FF-03 | originales y resolución de discrepancias |
| N02 | FF-04 | decisión humana identificable |
| I01 | PC oficina | medición posterior, límites de recursos e inferencia autorizada |
| G01 | Protección de main | propuesta de check nucleo-ci y autorización |
| W01 | Watchdog | especificación, checkpoints, recuperación sin duplicación y pruebas |

No sumar 45, 29 y 9 como una única suite: alcances y fuentes diferentes.

## Fuentes no incorporadas como originales
Instalador y código exacto Bala, manifiestos v0.6/v0.7/v0.7.1, logs originales, decisión REV04 y propuesta organizacional original: no accesibles directamente en esta revisión. La documentación de Gemini y el dictamen Claude fueron entregados a GPT por Alan; se incorporan resúmenes atribuidos, no copias certificadas. No se calcularon hashes de los originales ausentes.
