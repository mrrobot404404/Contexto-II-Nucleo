# Contexto II — Turno único y relevo

**Decisión de Alan:** implementar una vía de escritura para Núcleo y una agenda exclusiva para sus acciones. Sin cambios en roles, presupuesto, servicios ni acceso a otros proyectos.

## Fuentes oficiales
- [Estado del candado, TURNO.json](https://github.com/mrrobot404404/Contexto-II-Nucleo/blob/coord/turno/TURNO.json): único registro autoritativo de reserva. Rama de control, no rama de desarrollo.
- [Issue #1](https://github.com/mrrobot404404/Contexto-II-Nucleo/issues/1): espejo visible, señales de actividad y relevos. No usar el issue como mutex.
- [Agenda personal de Alan](../PENDIENTES-ALAN.md): única lista de acciones humanas.
- [Roles](../roles.md) y [Estado Maestro](../ESTADO-MAESTRO.md): no se modifican las facultades existentes.

## Inicio y cierre obligatorios, cualquier agente
1. Leer estado, agenda, roles y commit de alcance. Lecturas, diseño y auditoría de commit fijo pueden seguir en paralelo; no tocar código del encargo activo.
2. Para cambiar archivos compartidos o integrar main, solicitar turno al publicador autorizado por Alan, indicar agente, sesión, tarea, alcance, rama y commit base. El publicador consulta el candado y lo adquiere antes de empezar. No basta con un comentario.
3. Solo titular activo modifica el alcance compartido asignado. Los demás pueden redactar y publicar exclusivamente su propio relevo nuevo en su rama, si sus permisos lo permiten; no modifican el trabajo compartido. Señal de actividad cada 30 min (reserva normal 60 min); vencimiento significa POR CONFIRMAR, nunca LIBRE. No recuperar por silencio sin conciliar cambios locales y remotos.
4. Antes de integrar, el publicador verifica turno, identidad de la rama, base, revisión, CI del commit exacto y entrega de agenda. Solo propietario o publicador autorizado integra por PR. No integrar directamente main salvo inicialización de este control autorizada por Alan.
5. Cierre: entrega commit/PR y estado real del CI, estado de cambios locales, pendientes y delta de agenda o "agenda sin cambios". Registrar evidencia en issue, actualizar agenda en la misma entrega cuando corresponda, liberar candado explícitamente y reflejarlo en issue. CI verde por sí solo no libera turno. Si no hay cambios, registrar el relevo sin commit vacío.
6. Si el agente carece de acceso, entrega al publicador o a Alan un relevo con esos datos; no solicitar credenciales. No suponer que los chats externos se sincronizan solos.

## Exclusión implementada
El publicador puede operar desde un clon con sus credenciales Git ya autorizadas y Python 3.12 (versión del proyecto). Sin nuevas API keys por agente:

    python coordination/turno.py status
    python coordination/turno.py acquire --agent GPT --session SESION-01 --task "Encargo" --scope "Archivos autorizados" --branch trabajo/encargo --base SHA_COMPLETO
    python coordination/turno.py heartbeat --session SESION-01 --turn-id ID_DEVUELTO
    python coordination/turno.py release --session SESION-01 --turn-id ID_DEVUELTO --evidence "PR/commit/CI, entrega y agenda"
    python coordination/turno.py recover --session SESION-01 --turn-id ID_DEVUELTO --evidence "Conciliación comprobada y sin cambios perdidos"

Sustituir ejemplos por valores reales. El script crea un commit hijo del estado leído y lo publica sin force en coord/turno. Dos adquisiciones simultáneas generan commits divergentes: Git acepta como máximo una. Ante cualquier error, consultar de nuevo el estado; no reintentar a ciegas. Identificador de turno y sesión deben coincidir para señales y cierres. El script no valida por sí solo que el usuario sea el publicador ni que la evidencia sea verdadera: eso depende de permisos y verificación humana. No borrar, recrear ni forzar la rama de control; conservar historial. El issue se actualiza por el publicador después de confirmar el ref; si difiere prevalece TURNO.json. Los commits de coordinación usan [skip ci] para evitar repetir CI de código.

## Límite de seguridad comprobado
Al iniciar este encargo main aparecía protected=false. La consulta de rulesets devolvió HTTP 403: requiere GitHub Pro o repositorio público. No se adquiere plan ni se expone el repositorio. No hay una regla técnica que obligue a todo escritor con credenciales a respetar el candado. Hasta que Alan restrinja escritura a un único publicador y su cuenta propietaria, la exclusión se aplica a las transiciones del candado, no a pushes arbitrarios. Las copias locales y lecturas/chats externos no son observables. El publicador debe rechazar integraciones y cambios compartidos sin turno; no conceder escritura a agentes de lectura. Pendiente ALAN-05. No afirmar protección de main ni sincronización automática de interacciones invisibles.

## Evidencia de validación local
Con un repositorio Git bare temporal: exactamente un ganador entre dos commits hijos concurrentes; segunda adquisición y sesión ajena rechazadas; señal y cierre requieren identidad y cierre con evidencia; expiración no libera y recuperación exige evidencia. Cuatro grupos de pruebas pasaron localmente. Blob Git del script probado: e6449748fb80fe6d87cfd8095850bee323ab5b67. No son prueba de protección de main en GitHub ni de ejecución de CI del código de Núcleo.

## Relevos independientes por agente — decisión humana 2 dic 2026
Cada agente redacta su propio relevo al cerrar una ronda o entregar un avance, Markdown UTF-8 distinto: `handoffs/AAAA-MM-DD-AGENTE-RXX.md`. Incluir agente y rol, tarea recibida, qué hizo y entregó, archivos/commit/evidencia, pruebas ejecutadas/reportadas/no realizadas, pendientes y responsable, y acción concreta de Alan o ninguna. Redactar en paralelo, publicar solo el informe propio en rama separada si ya existe permiso, sin claves nuevas. Quien no tenga acceso entrega Markdown completo. Nadie redacta el relevo de otro agente. Dot consolida el Cuadro de Relevo, sin auditar código. Solo las acciones explícitas de Alan pasan a su agenda. El candado no impide redactar informes independientes; integrar en main sigue requiriendo turno y verificación.
