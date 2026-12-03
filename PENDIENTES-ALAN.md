# Pendientes de Alan | Contexto II — panel de decisiones

**Solo para Alan.** Aquí puedes decidir, elegir interlocutor, consultar respuestas y marcar avances. Los agentes consultan este archivo y entregan sus respuestas al publicador; no se autorizan a sí mismos.

**Siguiente acción: ALAN-05 (consulta con DeepSeek).** Las cinco acciones abiertas conservan sus IDs originales. No es necesario resolverlas todas en una sesión.

## Cómo usar esta página

1. Abre el pendiente correspondiente. Para editar, pulsa el lápiz de GitHub y cambia `[ ]` por `[x]`. Las casillas de un archivo Markdown no son botones ejecutables en la vista normal.
2. Marca un destinatario principal (y los revisores adicionales que necesites). Copia el mensaje preparado o pide al publicador que lo entregue.
3. El agente devuelve la respuesta solicitada; el publicador la registra en el mismo apartado, con fuente, fecha y commit si aplica.
4. Marca **una** decisión: autorizar el alcance indicado, rechazar o aplazar. Una decisión pendiente o ambigua no autoriza nada. Solo tu decisión expresa es válida; el publicador registra tu confirmación y enlace a la revisión del archivo. Marca **cerrado** únicamente cuando se cumpla la condición de cierre. Si falta información, deja la casilla abierta.

[Turno de escritura vigente](https://github.com/mrrobot404404/Contexto-II-Nucleo/issues/1) · [Protocolo de relevo](docs/TURNOS-Y-RELEVO.md) · [Estado Maestro](ESTADO-MAESTRO.md)

Si otro agente tiene el turno, comunica tu decisión al publicador para que quede registrada sin pisar su trabajo. La edición directa del archivo es un registro documental, no una ejecución automática. No incluye autorización general de gastos, producción, despliegues, credenciales ni motores reales.

---

## 1. ALAN-05 — Turno único y publicador de GitHub

**Estado:** pendiente de confirmación de permisos y validación del mecanismo. La decisión de implementar el turno ya está tomada; no hace falta repetirla.

**A quién corresponde (selecciona el interlocutor principal):**
- [ ] DeepSeek — recomendado; dictamen técnico del bloqueo y recuperación.
- [ ] GPT/Codex — publicador/ingeniería, si Alan lo designa para el encargo.
- [ ] Otro publicador autorizado: ____

**Revisión adicional, opcional:** [ ] Muse (trazabilidad) · [ ] Claude (exclusión simultánea).

**Mensaje preparado:**

> Revisa el protocolo de turno único de Contexto II, la rama coord/turno y el issue #1. Valida la exclusión entre dos escritores, el vencimiento sin liberación automática, el relevo y la publicación por PR. Confirma cómo restringir la escritura a un único publicador sin contratar GitHub Pro ni hacer público el repositorio. Dime qué debe hacer Alan y qué debe hacer el agente; no modifiques permisos sin autorización.

**Respuesta necesaria, dentro de esta página:**

| Dato requerido | Respuesta recibida |
|---|---|
| Dictamen del bloqueo y recuperación | Pendiente |
| Publicador propuesto y alcance | Pendiente |
| Comprobación de permisos de escritura | Pendiente |
| Riesgos, cambios imprescindibles y evidencia | Pendiente |
| Agente, fecha y fuente/commit | Pendiente |

**Decisión de Alan (una opción):**
- [ ] Autorizo que el publicador identificado abajo gestione turnos y publique mediante PR en este repositorio, respetando los permisos existentes y sin ampliar acceso ni contratar servicios.
- [ ] Rechazo la propuesta.
- [ ] Aplazo la decisión.

Publicador elegido (nombre/cuenta): ____  
Confirmación de Alan y fecha/fuente: ____  
Condiciones adicionales: ____

- [ ] **Cerrar ALAN-05:** publicador identificado, decisión registrada y permisos de escritura comprobados; dejar constancia de cualquier limitación técnica.

Fuente: [Protocolo](docs/TURNOS-Y-RELEVO.md) · [Turno #1](https://github.com/mrrobot404404/Contexto-II-Nucleo/issues/1). GitHub rechazó rulesets con 403 para el repositorio privado; main no estaba protegida en la última comprobación.

---

## 2. ALAN-01 — Dictamen íntegro de DeepSeek

**Estado:** pendiente. La reanudación ya está aprobada en laboratorio; no pedir rediseño desde cero.

**A quién corresponde:** [ ] DeepSeek (recomendado) · [ ] Otro interlocutor designado: ____

**Mensaje preparado:**

> Entrega el dictamen original de Semana 3 y reconcilia la expiración por ausencia de 24 horas con la congelación de TTL aprobada en laboratorio. Valida lab.record, presencia y presupuesto, señalando solo discrepancias y correcciones necesarias.

**Respuesta necesaria:**

| Dato requerido | Respuesta recibida |
|---|---|
| Dictamen íntegro o referencia accesible | Pendiente |
| Regla de ausencia y TTL acordada/propuesta | Pendiente |
| Validación de acción, presencia y presupuesto | Pendiente |
| Correcciones necesarias y criterios de aceptación | Pendiente |
| Agente, fecha y fuente | Pendiente |

**Decisión de Alan (una opción):**
- [ ] Autorizo la consulta y recepción del dictamen, sin cambios de código ni políticas.
- [ ] Rechazo la consulta.
- [ ] Aplazo la consulta.

Confirmación de Alan y fecha/fuente: ____  
Decisión posterior sobre las correcciones propuestas (si existen): ____

- [ ] **Cerrar ALAN-01:** dictamen íntegro recibido y discrepancias identificadas; cualquier implementación nueva requiere autorización separada.

Fuente: [Estado Maestro](ESTADO-MAESTRO.md) · [Reanudación](docs/SEMANA-3-REANUDACION.md).

---

## 3. ALAN-02 — Auditoría independiente

**Estado:** pendiente de decisión. La aprobación humana y el CI de laboratorio no sustituyen la auditoría.

**A quién corresponde:** [ ] Claude (recomendado) · [ ] Gemini (si Alan lo designa como auditor independiente) · [ ] Otro auditor independiente: ____

**Mensaje preparado:**

> Audita únicamente el commit y archivos que te entregue. Verifica que tus hallazgos correspondan a código existente; indica ruta, línea, commit, severidad P0–P3, reproducción y corrección. Distingue pruebas propias de las reportadas por GPT. No modifiques ni despliegues.

**Respuesta necesaria:**

| Dato requerido | Respuesta recibida |
|---|---|
| Auditor y commit exacto | Pendiente |
| Archivos accesibles y alcance | Pendiente |
| Dictamen, hallazgos P0–P3 y evidencias | Pendiente |
| Pruebas ejecutadas y limitaciones | Pendiente |
| Correcciones propuestas / condiciones | Pendiente |
| Agente, fecha y fuente | Pendiente |

**Decisión de Alan (una opción):**
- [ ] Autorizo reanudar la auditoría independiente, de solo lectura, con el alcance consignado.
- [ ] No autorizo reanudarla por ahora.
- [ ] Aplazo la decisión.

Auditor elegido y commit/alcance: ____  
Confirmación de Alan y fecha/fuente: ____

- [ ] **Cerrar ALAN-02:** decisión explícita registrada y, si se autorizó, dictamen recibido. Las correcciones pendientes se registran por separado; no se declara seguridad sin evidencia.

Fuente: [Encargo de auditoría](handoffs/SEMANA-3-CLAUDE.md) · [Reanudación](docs/SEMANA-3-REANUDACION.md).

---

## 4. ALAN-03 — Prueba aislada en Bala Server

**Estado:** pendiente de autorización específica.

**A quién corresponde:** [ ] GPT/Codex (ingeniería, recomendado) · [ ] DeepSeek (validación técnica) · [ ] Otro responsable autorizado: ____

**Mensaje preparado:**

> Propón una prueba aislada del nuevo flujo de reanudación en Bala Server. Indica commit, dependencias, comandos, casos de prueba, límites, aislamiento, rollback y evidencia final. Utiliza solo datos ficticios y no habilites servicios permanentes ni motores reales. No ejecutes hasta que Alan autorice ese alcance.

**Respuesta necesaria:**

| Dato requerido | Respuesta recibida |
|---|---|
| Responsable y commit exacto | Pendiente |
| Entorno, aislamiento y alcance | Pendiente |
| Casos, comandos y evidencia esperada | Pendiente |
| Rollback y criterios de aceptación | Pendiente |
| Resultado de ejecución (solo si fue autorizada) | Pendiente |
| Agente, fecha y fuente | Pendiente |

**Decisión de Alan (una opción):**
- [ ] Autorizo exclusivamente la prueba aislada descrita abajo, con datos ficticios, sin producción, gasto, servicio permanente ni motores reales.
- [ ] Rechazo la prueba.
- [ ] Aplazo la decisión.

Alcance exacto, commit y responsable: ____  
Confirmación de Alan y fecha/fuente: ____

- [ ] **Cerrar ALAN-03:** decisión registrada; si se autorizó, evidencia de prueba y limpieza/rollback entregada. No marcar como realizada solo por autorizar.

Fuente: [Estado Maestro](ESTADO-MAESTRO.md) · [Reanudación](docs/SEMANA-3-REANUDACION.md).

---

## 5. ALAN-04 — Decisión económica FF-04

**Estado:** pendiente de datos y decisión humana.

**A quién corresponde:** [ ] DeepSeek (recomendado) · [ ] Gemini (fuente de Rev.03, si se necesita aclaración) · [ ] Otro responsable: ____

**Mensaje preparado:**

> Recupera la definición exacta de FF-04 del consolidado Rev.03. Presenta opciones, costos en MXN, supuestos, riesgos y recomendación. Distingue cifras comprobadas de estimaciones. No contrates nada ni amplíes presupuesto.

**Respuesta necesaria:**

| Dato requerido | Respuesta recibida |
|---|---|
| Definición y fuente de FF-04 | Pendiente |
| Alternativas y costos en MXN | Pendiente |
| Beneficios, riesgos y supuestos | Pendiente |
| Recomendación y decisión concreta solicitada | Pendiente |
| Agente, fecha y fuente | Pendiente |

**Decisión de Alan (una opción):**
- [ ] Autorizo únicamente la evaluación económica y la preparación de una propuesta.
- [ ] Rechazo la propuesta económica.
- [ ] Aplazo la decisión.

Opción elegida o motivo de aplazamiento: ____  
Confirmación de Alan y fecha/fuente: ____

- [ ] **Cerrar ALAN-04:** decisión económica explícita registrada con evidencia. Cualquier gasto requiere autorización específica de monto, finalidad y alcance; esta casilla no autoriza compras.

Fuente: [Consolidado Gemini Rev.03](docs/consolidados/GEMINI-REV03.md).

---

## Cerrados

- [x] **ALAN-05A — Decidir si se implementa un turno único y agenda personal.** Decisión humana expresa del 2 dic 2026. [Issue #1](https://github.com/mrrobot404404/Contexto-II-Nucleo/issues/1) · [Entrega](https://github.com/mrrobot404404/Contexto-II-Nucleo/commit/542bd39258b68758a968044bbaacc396d0a9ba7d). La protección técnica de main no está acreditada; queda ALAN-05.

## Mantenimiento obligatorio para todos los agentes

- Consultar esta agenda al inicio y cierre de cada interacción de Contexto II. Entregar al publicador los cambios de acción, destinatario, respuesta, fuente y decisión humana; o declarar «agenda sin cambios». No crear commits vacíos.
- Solo Alan puede autorizar, rechazar o aplazar. El publicador transcribe decisiones expresas con fecha y referencia verificable, sin inferir consentimiento. Una respuesta técnica, una casilla marcada por un agente o un CI verde no constituyen autorización.
- Mantener una sola decisión seleccionada por acción; conservar IDs, decisiones anteriores y evidencias. Si una decisión cambia, agregar la nueva con fecha y motivo, sin borrar la anterior. Actualizar la siguiente acción y mover a Cerrados únicamente cuando proceda. No reabrir decisiones ya tomadas.
- Las acciones técnicas de otros agentes se gestionan por relevos; aquí solo figuran acciones y decisiones de Alan. Las respuestas se resumen dentro del apartado correspondiente con enlaces a evidencias completas, sin secretos.
- Quien no tenga GitHub entrega al publicador la respuesta en su chat; no necesita API key. El archivo no detecta chats externos automáticamente ni envía mensajes a otros agentes. El turno y las restricciones de escritura siguen vigentes.

Fuente inicial: [Estado Maestro d14c519](https://github.com/mrrobot404404/Contexto-II-Nucleo/blob/d14c5197c1e2d5c62424a597ff7aaf8c101ba61d/ESTADO-MAESTRO.md). Se conservan los cinco pendientes y el cierre ALAN-05A. Ninguna decisión nueva ha sido marcada por GPT.
