# CONTEXTO II — ESTADO MAESTRO DEL PROYECTO
**Última actualización:** 2026-12-02
**Autoridad final y responsable:** Alan Gibrán Angulo Conde
**Director Técnico:** DeepSeek (según estado maestro previo)
**Actualización:** GPT, por autorización expresa de Alan para actualizar directamente main.
**Repositorio oficial:** mrrobot404404/Contexto-II-Nucleo

## 0. REGLAS DEL JUEGO (LECTURA OBLIGATORIA)
Antes de proponer cambios, escribir código o sugerir estrategias, leer [roles.md](./roles.md), documento oficial de roles, límites y contingencia. Alan autorizó expresamente a GPT a sustituir temporalmente a Codex para implementar la semana 3 en laboratorio. No cambia la arquitectura ni los roles permanentes.

**Coordinación transversal con Gemini (03-dic-2026):** toda solicitud pasa por dot. Dot prepara insumos legibles desde el GitHub privado, los entrega en Drive y custodia ahí los resultados. Ver [procedimiento](docs/RELEVO-GEMINI.md).

## 1. Estado ejecutivo
- Fase de trabajo: semana 3, exclusivamente laboratorio en el alcance técnico aquí acreditado.
- COMPROBADO (repositorio): código base de semanas 1–2, FastAPI, PostgreSQL/pgvector, FSM, reservas, adaptadores, migraciones, pruebas y CI. Los tres commits hasta c5e9386 tienen CI exitoso.
- REPORTADO (R01): 45 pruebas superadas; no se ha cotejado aquí el conteo individual de logs.
- REPORTADO (consola y auditoría Claude): Bala v0.7.1 validado con 29/29 pruebas; auditoría independiente condicionada a simulación/laboratorio. No autoriza motores reales ni producción.
- COMPROBADO (transcripción de consola aportada): ciclo sintético 9/9 escenarios y 2/2 hashes, con autorización fixture; no acredita integración productiva ni ciclo PostgreSQL posterior completo.
- COMPROBADO (GitHub): implementación de Approval Queue y Telegram en `baaab11`; CI completo exitoso ([ejecución 46979143951](https://github.com/mrrobot404404/Contexto-II-Nucleo/actions/runs/46979143951)).
- COMPROBADO EN TRANSCRIPCIÓN APORTADA POR ALAN (02 dic 2026, 22:48:36 UTC): primera aprobación humana desde Telegram de solicitud ficticia de 5,001 centavos MXN en laboratorio independiente `nucleo-telegram-lab`. HTTP 202, `/status` mostró 0 pendientes y 1 aprobada; consulta PostgreSQL confirmó una decisión APPROVED, actor Telegram y coincidencia de payload_hash (`t`). No es una aprobación de ejecución ni acredita producción. Evidencia y límites en [Semana 3](docs/SEMANA-3.md).
- COMPROBADO EN TRANSCRIPCIONES APORTADAS POR ALAN (02 dic 2026): pruebas manuales de aprobación, rechazo, expiración simulada y persistencia tras reiniciar el bot completadas. Telegram `/status`: 0 PENDING, 1 APPROVED, 1 REJECTED, 1 EXPIRED, 0 SUPERSEDED. Consulta PostgreSQL: tres filas, dos decisiones humanas con hashes coincidentes; EXPIRED sin decisión humana. El bot fue iniciado en segundo plano; operación continua no acreditada. Auditoría independiente pendiente.
- COMPROBADO (GitHub Actions): fase de implementación y aceptación automatizada de reanudación post-aprobación COMPLETADA EN LABORATORIO. Commit técnico `3f7308c575cad08fdf01e5fbaf095960c79a9259`, [CI 47020460342](https://github.com/mrrobot404404/Contexto-II-Nucleo/actions/runs/47020460342) exitoso: Ruff, mypy estricto, migraciones, 19 unitarias, 19 integración (11 nuevas, incluidas R01–R04), 23 aceptación; 61/61 pruebas. [Detalle y límites](docs/SEMANA-3-REANUDACION.md). APROBADO por Alan en laboratorio; auditoría independiente no realizada y despliegue controlado pendiente. No autoriza gastos ni motores reales.
- Adaptador Ollama/LLM existente, integración real pendiente.
- COMPROBADO (transcripción de consola): enlace directo entre nodos, transferencia bidireccional e integridad de archivo; PC oficina candidata, no certificada.
- REPORTADO (Gemini Rev.03): TP-02 a TP-05 entregados como documentación/propuestas; FF-01 a FF-04 abiertos.

## 2. Gobernanza y decisiones vigentes
- **DECISIÓN HUMANA — APROBADO EN LABORATORIO (2026-12-02).** Alan, autoridad final, declaró expresamente «Dije aprobado y te exigo modificarlo por tu ineptitud». Se registra su aprobación de la fase de reanudación post-aprobación y su decisión de continuar sin esperar el dictamen de Gemini. Alan manifestó inconformidad con GPT por sus demoras, estrés y pérdida de tiempo, agravados por entregar un enlace a un repositorio privado en vez de un archivo directamente utilizable por Gemini. Responsabilidad del incidente de entrega: GPT. La aprobación humana no constituye un dictamen independiente de seguridad; este permanece no realizado. No implica autorización de producción, despliegue, motores reales ni gastos.
- Alan conserva autoridad final; Núcleo gobierna y Bala ejecuta dentro del mandato y privilegio mínimo.
- Se preservan los presupuestos registrados como decisiones de Alan en handoffs/R01.md: 300 MXN/mes, 50 MXN/tarea y 100 MXN de exposición. No constituyen autorización para gastos nuevos en este encargo.
- Cinco identidades técnicas: core, policy, executor, verifier, audit. No equivalen a áreas empresariales ni agentes de IA.
- La arquitectura de laboratorio no sustituye el contrato normativo íntegro v0.5.
- NEXO: abierto, sin autorización de implementación. No mezclar ERP, NASAKI, Bala y Núcleo ni sus datos.
- Regla de mantenimiento: solo Alan y DeepSeek pueden modificar este archivo, salvo autorización explícita de Alan para una actualización concreta. Esta actualización documental fue autorizada expresamente; no altera las atribuciones permanentes.

## 3. Siguiente trabajo (pendiente, no autorizado automáticamente)
1. Auditoría independiente de seguridad y calidad no realizada; Alan aprobó continuar en laboratorio sin esperar el dictamen. Se conserva como pendiente de seguridad, no como condición para continuar esta fase documental. Encargo por Claude ([encargo anterior](handoffs/SEMANA-3-CLAUDE.md) y [reanudación](docs/SEMANA-3-REANUDACION.md)). CI R01–R04 y pruebas funcionales manuales previas del bot acreditados. No repetir sin razón técnica.
2. Alan reportó aprobación del dictamen DeepSeek y autorizó la implementación según sus instrucciones explícitas del 02 dic. Obtener dictamen íntegro, reconciliar roles.md (expiración tras ausencia de 24 h) con la nueva congelación autorizada de TTL en laboratorio; validar con DeepSeek los supuestos de acción explícita lab.record, presencia y no ampliación del presupuesto. Programación del digest y prueba del nuevo flujo en laboratorio aislado de Bala Server pendientes; servicio permanente y datos reales requieren autorización específica.
3. Registrar/atender P1 de Bala: presupuesto global de hilos y fidelidad UTF-8; recuperar manifiesto v0.6 y acreditar rollback.
4. Recuperar FF-01 (contrato v0.5), FF-02 (propuesta organizacional), FF-03 (integridad REV04); FF-04 queda para decisión económica humana.
5. Cotejar contrato Núcleo–Bala, fencing, recibos, idempotencia y prueba integral PostgreSQL; incorporar Watchdog conforme a mandato.
6. Optimizar PC oficina, medir RAM disponible, definir límites operativos; motores reales solo con autorización separada.
7. Proponer protección de main con nucleo-ci; no cambiar configuraciones unilateralmente.

## 4. Índice de contexto compartido
- [Roles y contingencia](roles.md)
- [Entrega técnica Semana 3](docs/SEMANA-3.md)
- [Reanudación post-aprobación](docs/SEMANA-3-REANUDACION.md)
- [Expediente Gemini (sin dictamen)](handoffs/GEMINI-AUDITORIA-REANUDACION-R01.md)
- [Encargo de auditoría independiente Semana 3](handoffs/SEMANA-3-CLAUDE.md)
- [README técnico](README.md)
- [Consolidado histórico semanas 1–2](Contexto-II-Nucleo-semanas-1-2.md)
- [Ronda 01 histórica](handoffs/R01.md)
- [Relevo de actualización 2026-12-02](handoffs/ACTUALIZACION-2026-12-02.md)
- [Estado técnico y evidencias](docs/ESTADO-TECNICO.md)
- [Auditoría Claude](docs/auditorias/CLAUDE-BALA-V071.md)
- [Consolidado Gemini](docs/consolidados/GEMINI-REV03.md)
- [Infraestructura y conectividad](docs/INFRAESTRUCTURA.md)

**Límite:** código y prueba Telegram de laboratorio autorizados; Alan creó un entorno Docker independiente en Bala Server con migración exitosa y conexión Telegram real sobre datos ficticios. Sin despliegue productivo, modificación de la base operativa, gasto autorizado por la prueba ni motores reales. No se conceden nuevas autorizaciones. Las fuentes originales que no se hayan recuperado se mantienen como faltantes.

## Registro de recepción: reauditoría Núcleo R05 (03-dic-2026)

- **COMPROBADO (recepción documental):** Alan entregó el dictamen de Gemini para `f60062fc6c461303204bfb26cf33a2b3460f1190` ([PR #8](https://github.com/mrrobot404404/Contexto-II-Nucleo/pull/8)). El expediente privado de Drive es la ubicación designada del original. Este registro no sustituye ni modifica el expediente histórico R01/R02.
- **REPORTADO (dictamen Gemini R05):** P2 y P3 cerrados condicionalmente para laboratorio; queda la incertidumbre de entrega externa y la idempotencia de clientes directos depende de un identificador estable. P1 y las puertas de producción siguen abiertos. Gemini revisó estáticamente; no declaró pruebas propias ni verificación contra Telegram real.
- **COMPROBADO (CI):** [corrida 47100900948](https://github.com/mrrobot404404/Contexto-II-Nucleo/actions/runs/47100900948), 78 pruebas aprobadas para el commit indicado.
- **Estado de decisión:** revisión técnica de DeepSeek y cierre por Alan pendientes. No se asigna implementación de P1 ni se autoriza producción.
