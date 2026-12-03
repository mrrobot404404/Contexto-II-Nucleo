# Mis pendientes — Contexto II

**Prioridad actual: ejecutar el diagnóstico de ambos equipos y entregar sus dos informes.** Marca autorización cuando quieras que se haga lo indicado y «Hecho» cuando hayas recibido la respuesta y cumplido el pendiente. Puedes dejar una decisión pendiente.

## Por hacer

1. **ALAN-06 — Con GPT/Codex: ejecutar diagnóstico de PC y Bala.**
   - [ ] Autorizo ejecutar únicamente el diagnóstico local, sin instalar ni descargar modelos.
   - PC Windows: `py evaluar.py --node pc`. Bala Ubuntu: `python3 evaluar.py --node bala`. Extraer previamente el ZIP entregado en el chat.
   - **Respuesta necesaria:** enviar los dos archivos `RESULTADO-*.json` a GPT. GPT evalúa RAM, disco, aceleración y propone benchmark; no comprar todavía.
   - **Respuesta recibida:** Pendiente de ambos equipos.
   - [ ] Hecho: dos informes reales recibidos y evaluados. [Instrucciones](docs/EVALUACION-14B-28B.md).


2. **ALAN-05 — Preguntar a DeepSeek si el turno único funciona y quién debe publicar en GitHub.**
   - [ ] Autorizar la consulta a DeepSeek (alternativa: GPT/Codex; revisión: Muse o Claude).
   - **Respuesta necesaria:** si funciona, quién será el publicador y cómo limitar la escritura sin pagar ni hacer público el repositorio.
   - **Respuesta recibida / publicador elegido / decisión:** Pendiente.
   - [ ] Hecho: publicador designado por Alan y permisos comprobados. [Turno #1](https://github.com/mrrobot404404/Contexto-II-Nucleo/issues/1).

3. **ALAN-01 — Pedir a DeepSeek su dictamen completo de Semana 3.**
   - [ ] Autorizar la consulta a DeepSeek (alternativa: otro interlocutor que Alan designe).
   - **Respuesta necesaria:** documento original; resolver ausencia de 24 h, congelación del TTL, presencia, lab.record y presupuesto.
   - **Respuesta recibida / decisión:** Pendiente.
   - [ ] Hecho: dictamen recibido y discrepancias identificadas. [Reanudación](docs/SEMANA-3-REANUDACION.md).

4. **ALAN-02 — Pedir a Claude la auditoría independiente.**
   - [ ] Autorizar auditoría de solo lectura (Claude; alternativas: Gemini u otro auditor independiente designado por Alan).
   - **Respuesta necesaria:** commit exacto, dictamen, hallazgos P0–P3, evidencias, pruebas y correcciones.
   - **Auditor elegido / commit / respuesta recibida:** Pendiente.
   - [ ] Hecho: dictamen recibido o decisión explícita de aplazar/rechazar registrada. [Encargo](handoffs/SEMANA-3-CLAUDE.md).

5. **ALAN-03 — Revisar con GPT/Codex la prueba aislada en Bala Server.**
   - [ ] Autorizar únicamente la preparación del plan (GPT/Codex; revisión: DeepSeek).
   - **Respuesta necesaria:** commit, aislamiento, comandos, pruebas, rollback y criterio de éxito.
   - **Respuesta recibida / alcance / responsable:** Pendiente.
   - [ ] Autorizar la ejecución aislada una vez que Alan apruebe el alcance exacto anterior. Solo datos ficticios; sin producción, gastos, motores reales ni servicio permanente.
   - [ ] Hecho: decisión registrada y, si se ejecutó, evidencia de pruebas y limpieza entregada. [Estado Maestro](ESTADO-MAESTRO.md).

6. **ALAN-04 — Revisar con DeepSeek la decisión económica FF-04.**
   - [ ] Autorizar únicamente la evaluación (DeepSeek; alternativa de consulta: Gemini).
   - **Respuesta necesaria:** definición de FF-04, alternativas, costos MXN, riesgos y recomendación.
   - **Respuesta recibida / decisión económica:** Pendiente.
   - [ ] Hecho: decisión económica o aplazamiento explícito registrado. No autoriza compras. [Consolidado Rev.03](docs/consolidados/GEMINI-REV03.md).

## Terminados

- [x] **ALAN-05A — Autorizar la implementación del turno único y la agenda.** Decisión del 2 dic 2026. Implementado el registro; falta comprobar restricción de escritura en ALAN-05.

## Reglas breves

- Para marcar casillas en GitHub, pulsa el lápiz de edición y cambia `[ ]` por `[x]`. Si hay un turno activo, comunica la decisión al publicador. Puedes elegir otro destinatario o escribir «rechazado» / «aplazado» en la respuesta y decisión.
- Solo Alan autoriza. Las casillas habilitan únicamente el alcance escrito; no ejecutan automáticamente ninguna acción. El publicador registra confirmación, fecha, fuente y agente responsable en la respuesta de cada pendiente. No se infiere consentimiento; una decisión incompleta queda pendiente.
- Cada agente revisa esta lista al inicio y cierre de cualquier interacción, propone altas, cambios o cierres con evidencia y entrega al publicador el delta o «agenda sin cambios». Mantener IDs, decisiones históricas y respuestas; mover solo lo comprobado a Terminados. Sin commits vacíos ni permisos nuevos.
- Las lecturas y chats externos no se sincronizan por sí solos. [Protocolo de turnos](docs/TURNOS-Y-RELEVO.md) · [Estado Maestro](ESTADO-MAESTRO.md). GitHub no tiene protección obligatoria de main acreditada; no ampliar escritura, contratar ni hacer público el repositorio.

