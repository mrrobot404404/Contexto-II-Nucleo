# Relevo de auditoría — Semana 3 — Claude
Fecha: 2026-12-02. Emisor: GPT, sustituto temporal autorizado de Codex. Destinatario propuesto: Claude. Estado: pendiente de entrega por Alan y dictamen independiente.

## Insumos
- Código exacto [baaab11](https://github.com/mrrobot404404/Contexto-II-Nucleo/commit/baaab11efa2d0bd37e0d9ad3bf9c1ac0f72be900).
- CI [46979143951](https://github.com/mrrobot404404/Contexto-II-Nucleo/actions/runs/46979143951): success comprobado por GPT.
- [Estado maestro](../ESTADO-MAESTRO.md), [roles](../roles.md), [evidencia funcional](../docs/SEMANA-3.md).
- adapters/postgres_approval.py, adapters/telegram_approval.py, migrations/versions/0002_approval_queue.py y .sql, tests/integration/test_approval_queue.py, tests/unit/test_telegram_approval.py, dependencias y componentes preexistentes pertinentes. Alan puede proporcionar originales si Claude no tiene acceso GitHub.

## Encargo propuesto
Auditar sin modificar código, desplegar ni solicitar secretos. Separar comprobado, reportado y no verificado. Revisar especialmente:
1. Autenticación Telegram, autorización exclusiva, HMAC de callback, replay, mensajes modificados, filtración de datos y credenciales; aislamiento del laboratorio y confianza en el rol policy.
2. Integridad del payload, canonicalización JSON, permisos SQL SECURITY DEFINER/search_path, privilegios, consistencia entre estado/decisión y atomicidad con el log append-only.
3. Carreras, idempotencia, caducidad, pausa, política/mandato obsoletos, fallos de red, recuperación y reinicio; comprobar límites y riesgos residuales.
4. Cobertura de CI y evidencia manual. No repetir casos acreditados salvo motivo técnico explícito. No afirmar que la igualdad de hashes en consulta acredita recálculo independiente, ni que expiración simulada prueba tiempo real o reinicio del bot prueba reinicio de BD.
5. Confirmar que aprobar no permite ejecución/gasto por sí solo. Identificar bloqueos de integración, producción y operación permanente; no redefinir arquitectura, TTL ni presupuesto.

## Entregable
Dictamen con alcance, fuentes/versiones, hallazgos P0–P3, evidencia, impacto, corrección propuesta, criterios de aceptación y recomendación separada para laboratorio y producción. Registrar faltantes y pruebas no realizadas. No autorizar despliegue ni sustituir decisión de Alan. No contactar servicios ni acceder al servidor sin autorización específica. Reanudación controlada y publicación approval.decided quedan para definición de DeepSeek.
