# Pendientes de Alan | Contexto II

**Exclusivo para acciones de Alan.** Otros agentes pueden leer y proponer actualizaciones; no se asignan a sí mismos estas tareas. No hay que programar ni supervisar los turnos manualmente. El publicador autorizado mantiene esta lista.

**Siguiente acción: ALAN-05.** Continúa en orden; las decisiones de laboratorio ya tomadas no se reabren sin motivo.

## Por hacer, en orden

1. [ ] **ALAN-05 · Con el publicador autorizado: confirmar que solo él y tú conservan escritura en GitHub.** GitHub devolvió 403 para reglas de protección del repositorio privado sin Pro. No comprar plan ni hacer público el repositorio. El equipo sigue con lectura y entregas al publicador. [Registro de turno #1](https://github.com/mrrobot404404/Contexto-II-Nucleo/issues/1) · [Protocolo](docs/TURNOS-Y-RELEVO.md).
2. [ ] **ALAN-02 · Con Gemini: recibir y revisar los dictámenes R02.** Recepción de ambos informes comprobada el 3 dic; contraste estático de GPT realizado. Queda confirmar cierre de esta acción por Alan; auditoría parcial, P1 producción y P2 abiertos, P3 trazabilidad pendiente. [Relevo de revisión](handoffs/2026-12-03-GPT-REVISION-GEMINI-R02.md). No implica aprobación productiva.
3. [ ] **ALAN-03 · Con GPT/Codex y DeepSeek: decidir si autorizas la prueba aislada del nuevo flujo en Bala Server.** No implica autorizar producción, servicio permanente, gasto ni motores reales. [Estado Maestro](ESTADO-MAESTRO.md). Piloto ERP adelantado: recuperar último checkpoint de Work y confirmar capacidad/motor local y alcance aislado antes de ejecutar; objetivo 4 dic, límite 5 dic. [Plan 48h](docs/PILOTO-ERP-48H-R06.md). Actualización R07: Alan confirmó ZIP 0.7.1-dev; fuente seleccionada verificada. Solo falta acreditar capacidad/motor y autorización de ejecución aislada. [Recepción](docs/pilotos/ERP-RECEPCION-R07.md).
4. [ ] **ALAN-04 · Con DeepSeek: resolver FF-04 cuando estén los datos.** Decidir o aplazar expresamente; no es autorización de gasto. [Consolidado Gemini Rev.03](docs/consolidados/GEMINI-REV03.md).

## Cerrados

- [x] **ALAN-01 · Dictamen técnico sustituto GPT R03 y correcciones LAB.** Alan aprobó avanzar el 3 dic 2026 («Adelante»), tras explicación de alcance LAB. Original histórico DeepSeek no recuperado; no implica autorización de producción ni prueba física. [Dictamen R03](docs/DICTAMEN-TECNICO-GPT-SUSTITUCION-DEEPSEEK-R03.md).

- [x] **ALAN-05A · Decidir si se implementa un turno único y agenda personal.** Decisión humana expresa en conversación de 2 dic 2026. Implementación del candado y registro: [issue #1](https://github.com/mrrobot404404/Contexto-II-Nucleo/issues/1). La protección técnica de main no está acreditada; queda ALAN-05.

## Mantenimiento obligatorio

- En cada interacción de cualquier agente relacionada con este repositorio, comprobar la lista al inicio y al cierre. Si surge, cambia o concluye una acción de Alan, entregar el cambio concreto al publicador para incorporarlo antes de cerrar el relevo; si no hay cambio, registrar "agenda sin cambios" en el relevo. No se inventan tareas ni se crean commits vacíos.
- Cada acción lleva ID estable, orden, interlocutor, acción concreta, condición de cierre y fuente. Solo acciones humanas aquí; trabajo técnico va en el Estado Maestro/relevo.
- Alan puede indicar "hecho ALAN-XX" a cualquier agente o editar la casilla mediante el publicador; registrar su confirmación y evidencia al cerrar, mover a Cerrados y actualizar la siguiente acción. No cerrar por inferencia.
- Agentes sin escritura entregan el delta de agenda y la fuente al publicador; no necesitan API keys. No existe detección automática de chats externos o lecturas privadas: la sincronización exige entrega del agente.

Fuente inicial: [Estado Maestro d14c519](https://github.com/mrrobot404404/Contexto-II-Nucleo/blob/d14c5197c1e2d5c62424a597ff7aaf8c101ba61d/ESTADO-MAESTRO.md). Se conservan los cinco IDs originales; ALAN-05 se precisa y ALAN-05A separa la decisión ya tomada de la protección pendiente.
