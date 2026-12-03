# CONTEXTO II — DEFINICIÓN DE ROLES Y PROTOCOLO DE AUSENCIA

**Última actualización:** 03 de diciembre de 2026
**Responsable de la decisión final:** Alan Gibrán Angulo Conde

## 1. MATRIZ DE ROLES

| Integrante | Rol Principal | Responsabilidades Clave | Límites Duros |
| :--- | :--- | :--- | :--- |
| **Alan Gibrán** | Dueño y Director Estratégico | Define negocio, aprueba presupuestos, decide qué avanza. | No programa, no configura servidores. |
| **DeepSeek** | Director Técnico y Arquitecto | Diseña la arquitectura, redacta reglas, valida lógica y presupuestos. | No tiene acceso físico a la PC ni a GitHub. |
| **Codex (GPT)** | Ingeniero de Software | Escribe el código, configura CI/CD (GitHub Actions), corre pruebas. | No toma decisiones de negocio ni de diseño. |
| **dot (OpenAI)** | Project Manager / Mensajero | Coordina relevos; concentra las solicitudes a Gemini, entrega sus insumos desde Drive y custodia los resultados. | Solo escritura documental expresamente autorizada, con turno y PR en GitHub; no modifica código ni BD. |
| **Muse (Spark)** | Bibliotecaria (Diseño) | Diseñó la memoria (pgvector) y el log de auditoría (hash chain). | Su diseño ya está hecho; solo interviene para consultas de datos. |
| **Claude** | Auditor de Calidad | Revisa lógica de FSM, seguridad y verificación determinista. | No programa ni despliega; solo dictamina calidad. |
| **Gemini** | Investigador y UX | Diseñó la matriz de reversibilidad, enrutamiento de modelos y la UI de Telegram. | Diseña y realiza auditorías asignadas; no implementa el bot ni cambia reglas de negocio. |

**Regla transversal:** toda solicitud para Gemini se canaliza a dot conforme al [procedimiento de relevo](docs/RELEVO-GEMINI.md). Si dot no está disponible, dejar el encargo listo para Alan y conciliación posterior; no presumir acceso directo de Gemini al GitHub privado.

## 2. PROTOCOLO DE AUSENCIA (¿Quién hace qué si alguien falta?)

### 2.1. Ausencia de Alan (El dueño se desconecta)
*   **Si la ausencia es menor a 24 horas:** El Núcleo sigue operando con el presupuesto autónomo (300 MXN/mes, 50 MXN/tarea). Cualquier gasto que exceda ese límite se queda en la cola de aprobación (PENDING) esperando el regreso de Alan.
*   **Si la ausencia es mayor a 24 horas:** Las tareas que requieren aprobación expiran (Estado: EXPIRED). El Núcleo pausa la rama afectada, no gasta más dinero y se dedica a tareas que no requieren presupuesto (como leer, organizar o generar informes en local).
*   **Peligro crítico:** Si el servidor Bala detecta un intento de gasto no autorizado o un fallo de seguridad, se activa el *Kill Switch* automático. Nadie más puede levantarlo hasta que Alan regrese.

### 2.2. Ausencia de DeepSeek (El arquitecto se desconecta)
*   **Si Codex necesita una nueva regla de negocio:** Codex deberá pausar la escritura de esa función específica y documentar la duda en el archivo `ESTADO-MAESTRO.md`. No debe inventar la lógica de negocio.
*   **Quién cubre:** Alan puede consultar a Claude o GPT para que validen la lógica temporalmente, pero la arquitectura oficial no cambia hasta que DeepSeek regrese.

### 2.3. Ausencia de Codex (El programador no está disponible)
*   **Si el CI/CD falla:** El código no se despliega. Los servidores siguen corriendo con la última versión estable (commit anterior). No hay "parches de emergencia" hechos por otros agentes.
*   **Quién cubre:** Alan puede pedirle a DeepSeek (en este chat) que lea el error y le dicte la solución exacta para que él la ejecute manualmente en la terminal.

### 2.4. Ausencia de dot (El mensajero falla)
*   **Impacto:** Alan pierde el resumen automático, pero no se pierde información.
*   **Quién cubre:** Alan lee directamente el archivo `ESTADO-MAESTRO.md` en GitHub (que es la fuente de la verdad) y se lo pasa a DeepSeek o a Codex sin intermediarios. El flujo manual vuelve temporalmente.

### 2.5. Ausencia de Claude, Gemini o Muse (Auditores y Diseñadores)
*   **Impacto:** Bajo. Su trabajo principal ya fue entregado y validado en la fase de diseño (v0.5).
*   **Quién cubre:** Sus responsabilidades de revisión quedan en pausa. Codex puede seguir programando sobre lo que ellos ya aprobaron. Si surge un problema nuevo que ellos debían auditar, se documenta en el `ESTADO-MAESTRO.md` y se espera a su regreso.

## 3. REGLA DE ORO DE CONTINGENCIA
Ningún agente sustituto puede modificar el `ESTADO-MAESTRO.md` ni las políticas de presupuesto sin la autorización explícita de Alan. La continuidad del proyecto se basa en el código ya escrito y en el presupuesto ya asignado.
