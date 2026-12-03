# CONTEXTO II — PROTOCOLO INICIAL DE SINCRONIZACIÓN DE AGENTES

Fecha: 2026-12-02.
Emisor: GPT por encargo de Alan.
Estado: instrucción de coordinación; no cambia roles, políticas, permisos ni autorizaciones.
Repositorio privado: https://github.com/mrrobot404404/Contexto-II-Nucleo
Rama oficial: main. Referencia al preparar este protocolo: ccbc45a7727541800cc6cb4fdb4637911a4c3094.

## 0. Turno único y agenda de Alan (obligatorio)
Antes de cualquier interacción de Contexto II leer [turno vigente](https://github.com/mrrobot404404/Contexto-II-Nucleo/issues/1), verificar su [estado autoritativo](https://github.com/mrrobot404404/Contexto-II-Nucleo/blob/coord/turno/TURNO.json) y consultar [PENDIENTES-ALAN.md](../PENDIENTES-ALAN.md). Aplicar [protocolo de turnos y relevo](../docs/TURNOS-Y-RELEVO.md). Cualquier agente debe entregar al publicador el delta de agenda o declarar agenda sin cambios; no adquiere permisos por esta regla. Los lectores no se bloquean. Ningún cambio compartido ni integración en main empieza sin turno confirmado. Los informes individuales de cada agente pueden redactarse en paralelo y publicarse en su propia rama dentro de los permisos existentes.

## 1. Inicio de cada sesión de trabajo

Identifica tu agente y lee, por este orden:
1. [Roles y límites](../roles.md).
2. [Estado maestro](../ESTADO-MAESTRO.md).
3. [Evidencias Semana 3](../docs/SEMANA-3.md).
4. El relevo específico de tu función, si existe.

Comprueba el commit de los archivos efectivamente consultados. No utilices el hash anterior como si fuera siempre el último. Si no tienes acceso al repositorio privado, pide a Alan únicamente los documentos pertinentes. No finjas haber leído un enlace. Nunca solicites que se haga público el repositorio ni que se compartan tokens, contraseñas o secretos. Los agentes autorizados con integración GitHub pueden consultar main con los permisos estrictamente necesarios; los demás reciben documentos manualmente. No hay comunicación automática entre plataformas establecida.

Antes de actuar, confirma: agente, rol, fuentes realmente leídas, versión/commit, acceso disponible, encargo, limitaciones y cualquier discrepancia. Si falta una fuente necesaria, declárala y limita el trabajo a lo verificable. No repetir pruebas acreditadas salvo motivo técnico concreto.

## 2. Relevos actuales

### Claude — Auditor de Calidad
Lee [SEMANA-3-CLAUDE.md](SEMANA-3-CLAUDE.md), el código exacto baaab11 y las evidencias correspondientes. Entrega dictamen independiente P0–P3, distinguiendo laboratorio de producción. No modificar código, desplegar ni solicitar secretos.

### DeepSeek — Director Técnico y Arquitecto
Con los documentos que Alan proporcione (su rol no dispone de acceso directo a GitHub), definir el contrato de reanudación de tareas aprobadas: vinculación al payload y mandato, estados y transiciones, publicación approval.decided, idempotencia, revalidación de presupuesto y permisos, pausa y caducidad. Resolver explícitamente la diferencia entre TTL de proyecto 72 h y protocolo de ausencia superior a 24 h. Entregar diseño y criterios de aceptación para revisión de Alan. No ejecutar cambios ni conceder gastos.

### Gemini — Investigador y UX
Proponer el diseño del centro de supervisión Telegram: presentación de solicitudes, confirmación, estados, errores, digest y horario/zonas horarias, privacidad y límites. No implementar el bot ni alterar reglas de negocio. Distinguir opciones de decisiones aprobadas.

### Muse — Bibliotecaria
Atender consultas de memoria, pgvector, cadena de auditoría y trazabilidad cuando Alan o el director técnico lo soliciten. Identificar fuentes y relaciones entre evidencias, sin asignarse auditoría de seguridad ni implementación. No modificar código ni políticas.

### dot — Project Manager / Mensajero
Leer fuentes autorizadas en modo lectura. Elaborar Cuadro de Relevo: agente evaluado, tarea, archivos entregados, estado de pruebas, enlace y commit, pendientes y fuentes. Entregar a Alan para validación y distribución; no revisar código como auditor, escribir archivos del repositorio ni modificar BD.

### GPT/Codex — Ingeniería de Software
Conservar la implementación actual, comprobar el CI y atender hallazgos y diseños tras autorización expresa de Alan. No introducir reglas de negocio ni ejecutar integraciones reales sin mandato. La sustitución temporal de Codex por GPT no modifica roles permanentes. Prioridad técnica indicada por Alan el 2 dic: evaluación de Bala 14B y PC 28B aproximadamente, condicionada a mediciones antes de comprar, y aprendizaje económico medible. [Evaluación](../docs/EVALUACION-14B-28B.md).

## 3. Formato común de entrega

Cada agente devuelve un documento Markdown UTF-8 a Alan, identificado por agente y ronda, con:
- Fecha, agente, rol, encargo y versión/commit efectivamente consultado.
- Fuentes leídas, archivos entregados o propuestos.
- Afirmaciones etiquetadas COMPROBADO, REPORTADO o NO VERIFICADO, con fuente exacta.
- Resultados, estado de pruebas (ejecutadas o reportadas), discrepancias y faltantes.
- Propuestas, riesgos, criterios de aceptación y siguiente destinatario sugerido.
- Estado de autorización: decisión humana identificable o PROPUESTO — PENDIENTE DE ALAN.

Nombre obligatorio y único por agente y ronda: handoffs/AAAA-MM-DD-AGENTE-RXX.md. Cada agente redacta exclusivamente su propio relevo. Incluir expresamente qué hice y entregué, qué quedó pendiente y quién lo atiende, y acción que necesito de Alan (concreta o ninguna). Dot consolida los relevos recibidos en su Cuadro de Relevo sin auditar código. Solo acciones explícitas para Alan pasan a su agenda. Los agentes sin escritura entregan el contenido a Alan; el nombre no concede permisos de publicación. No sobrescribir relevos históricos. Alan o un agente expresamente autorizado registra los resultados y actualiza el estado maestro según roles.md.

## 4. Límites

La prueba Telegram usa datos ficticios. No compartir credenciales, ID personales, datos NASAKI ni otros proyectos. No crear tareas automáticas, no habilitar producción ni motores reales, no cambiar presupuestos. La aprobación registrada no es autorización de ejecución. La continuidad automática entre sesiones y plataformas aún no está implementada.

## 5. Mensaje de arranque reutilizable

Soy Alan, responsable de Contexto II. Sincronízate con el repositorio privado mrrobot404404/Contexto-II-Nucleo (main). Lee roles.md, ESTADO-MAESTRO.md y handoffs/INICIO-AGENTES.md, y después el documento del encargo que corresponda a tu rol. Comprueba qué fuentes realmente puedes leer y su versión; si no puedes acceder, dime qué archivos necesitas. No inventes datos ni permisos. Confirma tu rol, encargo y límites; realiza únicamente el trabajo autorizado y entrégame un relevo Markdown con fuentes, resultados, pendientes y propuesta de siguiente paso. No modifiques el estado maestro ni las políticas sin mi autorización explícita.
