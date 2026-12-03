# Contexto II — Fecha objetivo de inicio productivo
2026-12-03 | R04 | Alan autoriza correcciones LAB, solicita fecha promesa. **Meta propuesta: lunes 21 de diciembre de 2026, 09:00 America/Merida, producción inicial restringida y supervisada.** Fecha de planificación, no garantía ni permiso de activar; sin trabajo autónomo entre sesiones. No ampliar alcance a ERP/NASAKI, motores reales o gastos sin aprobación específica.
| Ventana | Entregable / puerta |
|---|---|
| 3–5 dic | Paquete A: recuperación gateway, outbox durable, auditoría PAUSED/STALE; CI y pruebas de fallos |
| 6–9 dic | P1 frontera de identidad, ACL y presencia; recuperación documentos v0.5/DDL; corrección hallazgos Bala y cotejo contrato |
| 10–12 dic | Digest simulado, integración aislada Núcleo–Bala, fencing/recibos/rollback, revisión independiente Gemini |
| 13 dic | Go/no-go para piloto, evidencia y autorización explícita; no piloto real si falla puerta |
| 14–20 dic | Piloto supervisado de siete días, alcance LAB sintético y sin gasto, únicamente si autorizado; comprobar recuperación y entrega incierta |
| 21 dic 09:00 | Go/no-go humano; arranque productivo acotado solo con todos los requisitos satisfechos |
Puertas obligatorias: P1/P2/P3 resueltos y verificados en commit exacto, cero P0/P1 abiertos, matriz v0.5 y DDL conciliados, contrato Bala verificado, rollback/restauración comprobados, auditoría independiente favorable, prueba de piloto y permisos/budget/monitorización/kill switch, alcance productivo explícito y autorización de Alan. No declarar cerradas brechas por calendario. Si falta una puerta, mantener LAB y replanificar. FF-04 sigue decisión humana pendiente si afecta producción. La fecha no se obtiene por automatización ni implica trabajo en segundo plano.
