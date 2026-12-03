# CONTEXTO II — EXPEDIENTE AUTOCONTENIDO DE AUDITORÍA PARA GEMINI
Fecha: 2026-12-02. Emisor: GPT, implementador temporal. Gemini: auditor sustituto puntual, a solicitud de Alan. Estado: pendiente de dictamen y decisión humana.
Repositorio privado: https://github.com/mrrobot404404/Contexto-II-Nucleo
Código congelado: 3f7308c575cad08fdf01e5fbaf095960c79a9259
Documentación: 3696130d6f091de78b950bfdd020200f3ff14c67
CI técnico: https://github.com/mrrobot404404/Contexto-II-Nucleo/actions/runs/47020460342 — success; 19 unitarias, 19 integración (11 nuevas), 23 aceptación; 61/61. Ruff, mypy estricto y migraciones exitosas. CI documental: https://github.com/mrrobot404404/Contexto-II-Nucleo/actions/runs/47020775529 — success. Resultados comprobados por GPT consultando GitHub Actions, no ejecución independiente de Gemini.

## Encargo de una sola ronda
Realiza una auditoría estática independiente del ciclo post-aprobación. No tienes que acceder a GitHub: los anexos son copias textuales de 17 archivos recuperados del commit indicado. No es el repositorio completo; no incluye dependencias instalables, logs completos, credenciales ni archivos locales. Declara las limitaciones. No repitas pruebas acreditadas sin razón técnica; no te limites a confirmar que existen o a aceptar CI verde. Busca bypasses, carreras, efectos duplicados, autorizaciones obsoletas, pérdida de evidencia o fallos de recuperación. No modificar código ni desplegar.
## Requisitos autorizados por Alan
1. Comparar payload_hash, mandate_version y policy_version con originales; discrepancia => CORRECTING.
2. Revalidar PostgresBudget.reservar antes de READY; saldo insuficiente => BLOCKED, INSUFFICIENT_BUDGET y notificación.
3. CONSUMED bajo SELECT FOR UPDATE y transacción única.
4. Congelar TTL tras más de 24 h de ausencia humana.
5. Núcleo registra actions AUTHORIZED, no llama directamente a la herramienta.
R01 feliz, R02 payload alterado, R03 presupuesto insuficiente, R04 caída/reinicio sin duplicar acción. Dictamen íntegro de DeepSeek no disponible al implementador; no atribuirle detalles no documentados. roles.md anterior prescribe expiración tras 24h; nueva instrucción explícita de Alan congela TTL en laboratorio. Reconciliación normativa pendiente.
## Matriz de revisión prioritaria
- R01: atomicidad READY, retención, CONSUMED, acción AUTHORIZED, autorización y log; vínculo original/decisión/acción.
- R02: hash recalculado, versiones vigentes, identidad, estados, originales y migración de legado.
- R03: límites económicos, concurrencia, retenciones, bloqueo y aviso durable. Aprobar no incrementa presupuesto.
- R04: rollback, respuesta perdida, concurrencia, fencing, UNKNOWN, recibos y reconciliación. BalaDouble no equivale a Bala real.
- Seguridad: SECURITY DEFINER, search_path, grants y triggers, permisos core/policy/executor, rutas alternativas de bypass, TOCTOU y orden de locks, revocación tras autorización.
- Ausencia: reloj persistente, eventos retrasados/repetidos, congelación y retorno, vencimientos, deadline y kill switch. Validar ventana de 5 min y señal de presencia como decisiones técnicas del implementador.
- Integración: lab.record explícita, outbox approval.decided, worker opt-in; contrato v0.5 incompleto. Telegram: identidad, HMAC, privacidad, avisos y replay. No inventar cobertura de pruebas faltantes.
## Dictamen requerido (una sola respuesta, conclusión breve)
1. Identidad, versión exacta, fuentes leídas y alcance.
2. Tabla R01–R04: COMPROBADO por lectura / REPORTADO por CI / NO VERIFICADO; evidencia exacta.
3. Hallazgos P0 crítico/P1 alto/P2 medio/P3 bajo con archivo y función/línea, escenario, impacto, corrección mínima y criterio de aceptación. Si no hay, no inventar.
4. APROBADO / CONDICIONADO / RECHAZADO para laboratorio, con condiciones concretas. No aprobar sin reservas ante un bypass P0/P1. Producción e integración real NO AUTORIZADAS.
5. Una siguiente acción prioritaria y responsable. Solicitar insumos faltantes únicamente si indispensables, agrupados.
No se solicita voto favorable predeterminado. Alan conserva decisión final. Entrega Markdown UTF-8 a Alan; no publicar ni modificar la fuente oficial.
## Índice
- roles.md | 3f7308c575cad08fdf01e5fbaf095960c79a9259 | blob 1fbc25a823e09d6dbe8bd3161540c30780ead6cd
- core/orchestrator.py | 3f7308c575cad08fdf01e5fbaf095960c79a9259 | blob abcbfff44f9b3d7d5847017be8055bbb7c17d460
- adapters/postgres_budget.py | 3f7308c575cad08fdf01e5fbaf095960c79a9259 | blob 455dd904c81cd41f9c4d31a5ac37d3c81d19632c
- adapters/postgres_store.py | 3f7308c575cad08fdf01e5fbaf095960c79a9259 | blob 3397f0ff7f310e400013a73421d22849c6f7d787
- adapters/postgres_approval.py | 3f7308c575cad08fdf01e5fbaf095960c79a9259 | blob 2c7c1490419fa0ff5ea169d9da7579bb33c87b33
- adapters/postgres_resume.py | 3f7308c575cad08fdf01e5fbaf095960c79a9259 | blob ec03350c29e4a51edb895e8ba139428353cfa205
- adapters/postgres_execution.py | 3f7308c575cad08fdf01e5fbaf095960c79a9259 | blob 8717ada34289c8b12090bb724beeee96eb436619
- adapters/telegram_approval.py | 3f7308c575cad08fdf01e5fbaf095960c79a9259 | blob 79d17d15fcb26efe7aa03dc3c9fec50d12619fc1
- migrations/versions/0001_nucleo_lab.sql | 3f7308c575cad08fdf01e5fbaf095960c79a9259 | blob f1e8f0cbc74a79578089812955b3aa4e5b0f2a48
- migrations/versions/0003_approval_resume.sql | 3f7308c575cad08fdf01e5fbaf095960c79a9259 | blob f55c70205772710bbfa2a9e4e7a5400300f0d3ab
- tests/integration/test_approval_resume.py | 3f7308c575cad08fdf01e5fbaf095960c79a9259 | blob 5a0c4b67e96cd3efcd555785ab983b159d964a2f
- config/permissions.yaml | 3f7308c575cad08fdf01e5fbaf095960c79a9259 | blob 7a405c9cee43f30cbe7fe219b7c5912505c210f4
- config/lab.py | 3f7308c575cad08fdf01e5fbaf095960c79a9259 | blob 1f4660d720ff5725268432fb9316ba18ddbdaea4
- adapters/postgres_common.py | 3f7308c575cad08fdf01e5fbaf095960c79a9259 | blob 17caf8dfb35cbca211a775bdf8dd30172bd26177
- core/budget.py | 3f7308c575cad08fdf01e5fbaf095960c79a9259 | blob 5fe233a1f0c53675e86b1a21322d9615792d142b
- adapters/postgres_log.py | 3f7308c575cad08fdf01e5fbaf095960c79a9259 | blob 65dc7ed67cec040001eeba4968c8c29e0eb4199d
- docs/SEMANA-3-REANUDACION.md | 3696130d6f091de78b950bfdd020200f3ff14c67 | blob 42d0cbda9e010b13ccfbdcab81a49269da690482

---

## ANEXO: roles.md
Commit: 3f7308c575cad08fdf01e5fbaf095960c79a9259; blob: 1fbc25a823e09d6dbe8bd3161540c30780ead6cd.

````
# CONTEXTO II — DEFINICIÓN DE ROLES Y PROTOCOLO DE AUSENCIA

**Última actualización:** 02 de diciembre de 2026
**Responsable de la decisión final:** Alan Gibrán Angulo Conde

## 1. MATRIZ DE ROLES

| Integrante | Rol Principal | Responsabilidades Clave | Límites Duros |
| :--- | :--- | :--- | :--- |
| **Alan Gibrán** | Dueño y Director Estratégico | Define negocio, aprueba presupuestos, decide qué avanza. | No programa, no configura servidores. |
| **DeepSeek** | Director Técnico y Arquitecto | Diseña la arquitectura, redacta reglas, valida lógica y presupuestos. | No tiene acceso físico a la PC ni a GitHub. |
| **Codex (GPT)** | Ingeniero de Software | Escribe el código, configura CI/CD (GitHub Actions), corre pruebas. | No toma decisiones de negocio ni de diseño. |
| **dot (OpenAI)** | Project Manager / Mensajero | Lee el Estado Maestro, contrasta informes, prepara prompts y resúmenes para Alan. | Cero permisos de escritura (no modifica código ni BD). |
| **Muse (Spark)** | Bibliotecaria (Diseño) | Diseñó la memoria (pgvector) y el log de auditoría (hash chain). | Su diseño ya está hecho; solo interviene para consultas de datos. |
| **Claude** | Auditor de Calidad | Revisa lógica de FSM, seguridad y verificación determinista. | No programa ni despliega; solo dictamina calidad. |
| **Gemini** | Investigador y UX | Diseñó la matriz de reversibilidad, enrutamiento de modelos y la UI de Telegram. | No implementa el bot; solo define el diseño. |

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
````

---

## ANEXO: core/orchestrator.py
Commit: 3f7308c575cad08fdf01e5fbaf095960c79a9259; blob: abcbfff44f9b3d7d5847017be8055bbb7c17d460.

````
from __future__ import annotations

import asyncio

from core.reservas import Etapa, IntentoDecision, ReservaTipo, aplica, evaluar_con_presupuesto
from interfaces.ports import ApprovalResumer, BudgetStore, DecisionLog, LLMProvider, Workflow


class Orchestrator:
    def __init__(
        self,
        workflow: Workflow,
        llm: LLMProvider,
        budgets: BudgetStore,
        log: DecisionLog,
        approvals: ApprovalResumer | None = None,
    ) -> None:
        self.workflow = workflow
        self.llm = llm
        self.budgets = budgets
        self.log = log
        self.approvals = approvals

    async def _passes(self, intent: IntentoDecision, stage: Etapa) -> bool:
        if not aplica(intent, stage):
            return True
        reservation = await evaluar_con_presupuesto(self.budgets, intent, stage)
        await self.log.registrar(
            {
                "task_id": str(intent.task_id),
                "stage": stage.value,
                "reservation": reservation.value,
            }
        )
        if reservation is ReservaTipo.NINGUNA:
            return True
        await self.workflow.request_approval(intent, reservation)
        return False

    async def run_once(self) -> bool:
        # Durable approval consumption is separate from direct action dispatch.
        if self.approvals is not None and await self.approvals.resume_next():
            return True
        work = await self.workflow.perceive()
        if work is None:
            return False
        if not await self._passes(work.intent, Etapa.PRE_LLM):
            return True
        plan = await self.workflow.interpret(work, await self.llm.generate(work.prompt))
        intents = (plan.intent, *plan.actions)
        if any(
            (item.project_id, item.task_id) != (work.intent.project_id, work.intent.task_id)
            for item in intents
        ):
            raise ValueError("El plan no corresponde a la tarea percibida")
        if not await self._passes(plan.intent, Etapa.POST_PLAN):
            return True
        for action in plan.actions:
            if not await self._passes(action, Etapa.PRE_ACCION):
                return True
            receipt = await self.workflow.act(action)
            await self.log.registrar({"task_id": str(action.task_id), "receipt": receipt})
            if receipt.get("status") == "UNKNOWN":
                return True
        return True

    async def run(self, stop: asyncio.Event, poll_seconds: float = 1.0) -> None:
        while not stop.is_set():
            if not await self.run_once():
                try:
                    await asyncio.wait_for(stop.wait(), poll_seconds)
                except TimeoutError:
                    continue
````

---

## ANEXO: adapters/postgres_budget.py
Commit: 3f7308c575cad08fdf01e5fbaf095960c79a9259; blob: 455dd904c81cd41f9c4d31a5ac37d3c81d19632c.

````
from __future__ import annotations

from datetime import date
from uuid import UUID, uuid4

from asyncpg import Connection, Pool, Record

from adapters.postgres_common import BUDGET_ACTION_LOCK, BUDGET_PROJECT_LOCK, TASK_LOCK, lock
from core.budget import EXPOSURE_LIMIT, Budget, BudgetUnavailable, InsufficientBudget, money
from core.data import Conflict

PERIOD = "date_trunc('month', CURRENT_TIMESTAMP AT TIME ZONE 'America/Mexico_City')::date"


async def _budget(conn: Connection, project_id: UUID, task_id: UUID | None, period: date) -> Budget:
    row = await conn.fetchrow(
        """
        SELECT COALESCE(a.autorizado, (p.autonomous_budget_mxn * 100)::bigint) AS authorized,
               COALESCE(a.confirmado, 0) AS confirmed,
               COALESCE(a.exposicion, 0) AS exposure,
               COALESCE(a.retenciones, 0) AS held,
               (p.autonomous_task_budget_mxn * 100)::bigint AS task_limit,
               (SELECT COALESCE(sum(CASE WHEN status='CONFIRMED' THEN actual ELSE amount END),0)
                FROM nucleo_lab.budget_entries WHERE task_id=$2 AND status <> 'RELEASED'
               ) AS task_committed,
               (SELECT COALESCE(sum(exposicion),0) FROM nucleo_lab.budget_accounts
                WHERE project_id=$1) AS project_exposure
        FROM nucleo_lab.projects p
        LEFT JOIN nucleo_lab.budget_accounts a ON a.project_id=p.id AND a.period=$3
        WHERE p.id=$1
        """,
        project_id,
        task_id,
        period,
    )
    if row is None:
        raise BudgetUnavailable("Proyecto sin presupuesto")
    return Budget(
        row["authorized"],
        row["confirmed"],
        row["exposure"],
        row["held"],
        row["task_limit"],
        int(row["task_committed"]),
        int(row["project_exposure"]),
    )


async def _lock_account(conn: Connection, project_id: UUID, period: date) -> None:
    row = await conn.fetchrow(
        """
        SELECT project_id FROM nucleo_lab.budget_accounts
        WHERE project_id=$1 AND period=$2 ORDER BY project_id, period FOR UPDATE
        """,
        project_id,
        period,
    )
    if row is None:
        raise BudgetUnavailable("Cuenta mensual inexistente")


async def _locked_entry(conn: Connection, reservation_id: UUID) -> Record:
    sql = "SELECT * FROM nucleo_lab.budget_entries WHERE reservation_id=$1"
    entry = await conn.fetchrow(sql, reservation_id)
    if entry is None:
        raise BudgetUnavailable("Retención inexistente")
    await lock(conn, BUDGET_PROJECT_LOCK, entry["project_id"])
    await _lock_account(conn, entry["project_id"], entry["period"])
    refreshed = await conn.fetchrow(sql, reservation_id)
    if refreshed is None:
        raise BudgetUnavailable("Retención inexistente")
    return refreshed


async def expose(conn: Connection, reservation_id: UUID) -> None:
    entry = await _locked_entry(conn, reservation_id)
    if entry["status"] != "HELD":
        raise Conflict("Solo una retención activa puede pasar a exposición")
    exposure = await conn.fetchval(
        "SELECT COALESCE(sum(exposicion), 0) FROM nucleo_lab.budget_accounts WHERE project_id=$1",
        entry["project_id"],
    )
    if exposure + entry["amount"] > EXPOSURE_LIMIT:
        raise InsufficientBudget("La acción supera el límite de exposición pendiente")
    await conn.execute(
        """UPDATE nucleo_lab.budget_accounts
           SET retenciones=retenciones-$3, exposicion=exposicion+$3
           WHERE project_id=$1 AND period=$2""",
        entry["project_id"],
        entry["period"],
        entry["amount"],
    )
    await conn.execute(
        "UPDATE nucleo_lab.budget_entries SET status='EXPOSED' WHERE reservation_id=$1",
        reservation_id,
    )


async def confirm(
    conn: Connection,
    reservation_id: UUID,
    actual: int,
    *,
    from_receipt: bool = False,
) -> None:
    money(actual)
    entry = await _locked_entry(conn, reservation_id)
    if entry["status"] == "CONFIRMED" and entry["actual"] == actual:
        return
    if entry["status"] != ("EXPOSED" if from_receipt else "HELD"):
        raise Conflict("No se puede confirmar esta retención")
    if actual > entry["amount"]:
        raise InsufficientBudget("Costo real mayor que la retención")
    held = entry["amount"] if entry["status"] == "HELD" else 0
    exposed = entry["amount"] if entry["status"] == "EXPOSED" else 0
    await conn.execute(
        """UPDATE nucleo_lab.budget_accounts
           SET retenciones=retenciones-$3, exposicion=exposicion-$4, confirmado=confirmado+$5
           WHERE project_id=$1 AND period=$2""",
        entry["project_id"],
        entry["period"],
        held,
        exposed,
        actual,
    )
    await conn.execute(
        "UPDATE nucleo_lab.budget_entries SET status='CONFIRMED', actual=$2 WHERE reservation_id=$1",
        reservation_id,
        actual,
    )


class PostgresBudget:
    def __init__(self, pool: Pool) -> None:
        self.pool = pool

    async def snapshot(self, project_id: UUID, task_id: UUID | None) -> Budget:
        async with self.pool.acquire() as conn:
            period = await conn.fetchval(f"SELECT {PERIOD}")
            return await _budget(conn, project_id, task_id, period)

    async def reservar(
        self,
        project_id: UUID,
        monto: int,
        action_id: UUID,
        *,
        task_id: UUID | None = None,
        connection: Connection | None = None,
    ) -> UUID:
        if money(monto) == 0:
            raise ValueError("La retención debe ser positiva")
        if connection is not None:
            if not connection.is_in_transaction():
                raise ValueError("Se requiere transacción activa")
            return await self._reserve(connection, project_id, monto, action_id, task_id)
        async with self.pool.acquire() as conn, conn.transaction():
            return await self._reserve(conn, project_id, monto, action_id, task_id)

    @staticmethod
    async def _reserve(
        conn: Connection, project_id: UUID, monto: int, action_id: UUID, task_id: UUID | None,
    ) -> UUID:
        if task_id is not None:
            await lock(conn, TASK_LOCK, task_id)
            actual_project = await conn.fetchval(
                "SELECT project_id FROM nucleo_lab.tasks WHERE task_id=$1",
                task_id,
            )
            if actual_project != project_id:
                raise BudgetUnavailable("La tarea no pertenece al proyecto")
        await lock(conn, BUDGET_ACTION_LOCK, action_id)
        previous = await conn.fetchrow(
            "SELECT * FROM nucleo_lab.budget_entries WHERE action_id=$1",
            action_id,
        )
        if previous is not None:
            if (previous["project_id"], previous["amount"], previous["task_id"]) != (
                project_id,
                monto,
                task_id,
            ):
                raise Conflict("action_id vinculado a otra retención")
            reservation: UUID = previous["reservation_id"]
            return reservation
        await lock(conn, BUDGET_PROJECT_LOCK, project_id)
        period = await conn.fetchval(f"SELECT {PERIOD}")
        await conn.execute(
            """
            INSERT INTO nucleo_lab.budget_accounts (project_id, period, autorizado)
            SELECT id, $2, (autonomous_budget_mxn * 100)::bigint
            FROM nucleo_lab.projects WHERE id=$1 ON CONFLICT DO NOTHING
            """,
            project_id,
            period,
        )
        await _lock_account(conn, project_id, period)
        budget = await _budget(conn, project_id, task_id, period)
        if monto > budget.available or (task_id is not None and not budget.allows(monto)):
            raise InsufficientBudget("Saldo o tope de tarea insuficiente")
        reservation = uuid4()
        await conn.execute(
            """INSERT INTO nucleo_lab.budget_entries
               (reservation_id, project_id, period, task_id, action_id, amount, status)
               VALUES ($1,$2,$3,$4,$5,$6,'HELD')""",
            reservation,
            project_id,
            period,
            task_id,
            action_id,
            monto,
        )
        await conn.execute(
            """UPDATE nucleo_lab.budget_accounts SET retenciones=retenciones+$3
               WHERE project_id=$1 AND period=$2""",
            project_id,
            period,
            monto,
        )
        return reservation

    async def confirmar(self, reservation_id: UUID, costo_real: int) -> None:
        async with self.pool.acquire() as conn, conn.transaction():
            await confirm(conn, reservation_id, costo_real)

    async def liberar(self, reservation_id: UUID) -> None:
        async with self.pool.acquire() as conn, conn.transaction():
            entry = await _locked_entry(conn, reservation_id)
            if entry["status"] == "RELEASED":
                return
            if entry["status"] != "HELD":
                raise Conflict("La retención ya fue confirmada o tiene efecto incierto")
            await conn.execute(
                """UPDATE nucleo_lab.budget_accounts SET retenciones=retenciones-$3
                   WHERE project_id=$1 AND period=$2""",
                entry["project_id"],
                entry["period"],
                entry["amount"],
            )
            await conn.execute(
                "UPDATE nucleo_lab.budget_entries SET status='RELEASED' WHERE reservation_id=$1",
                reservation_id,
            )
````

---

## ANEXO: adapters/postgres_store.py
Commit: 3f7308c575cad08fdf01e5fbaf095960c79a9259; blob: 3397f0ff7f310e400013a73421d22849c6f7d787.

````
from __future__ import annotations

from datetime import UTC, datetime
from uuid import NAMESPACE_URL, UUID, uuid5

from asyncpg import Connection, Pool

from adapters.postgres_common import (
    EVENT_LOCK,
    PAUSE_LOCK,
    POLICY_LOCK,
    TASK_LOCK,
    exclusive,
    lock,
    paused,
    policy_version,
    shared,
)
from adapters.postgres_log import append_in
from core.approval import TTL, ApprovalState
from core.data import Conflict, Document, canonical, sha256
from core.fsm import State, StateSnapshot, Transition, TransitionTable, transition
from core.permissions import Permissions, Principal
from core.reservas import ReservaTipo
from interfaces.ports import Submission
from validators.schema import Schema202012

CAS = """
UPDATE nucleo_lab.tasks t
SET estado=$4, state_version=t.state_version+1, reason_code=$5, reason=$6
WHERE t.task_id=$1 AND t.estado=$2 AND t.state_version=$3
  AND ($7::uuid IS NULL OR t.project_id=$7)
  AND ($8::integer IS NULL OR t.mandate_version=$8)
  AND ($4 <> 'ACCEPTED' OR (
    EXISTS (SELECT FROM nucleo_lab.objective_coverage c WHERE c.task_id=$1 AND c.required)
    AND EXISTS (
        SELECT FROM nucleo_lab.verification_runs v
        WHERE v.task_id=$1 AND v.state_version=$3 AND v.verdict='PASS'
          AND NOT EXISTS (
              SELECT FROM nucleo_lab.objective_coverage c WHERE c.task_id=$1 AND c.required
                AND (v.criteria -> c.criterion_id) IS DISTINCT FROM 'true'::jsonb
          )
    )
    AND NOT EXISTS (
        SELECT FROM nucleo_lab.actions a JOIN nucleo_lab.effect_receipts e USING (action_id)
        WHERE a.task_id=$1 AND e.status='UNKNOWN'
    )
  ))
RETURNING t.state_version
"""


async def _cas(
    conn: Connection,
    change: Transition,
    project_id: UUID | None = None,
    mandate_version: int | None = None,
) -> bool:
    version = await conn.fetchval(
        CAS,
        change.task_id,
        change.current.state.value,
        change.current.version,
        change.target.value,
        change.reason_code,
        change.reason,
        project_id,
        mandate_version,
    )
    return version is not None


class PostgresStore:
    def __init__(self, pool: Pool, allowed: TransitionTable, schema: Schema202012) -> None:
        self.pool = pool
        self.allowed = allowed
        self.schema = schema

    async def get(self, task_id: UUID) -> StateSnapshot | None:
        row = await self.pool.fetchrow(
            "SELECT estado,state_version FROM nucleo_lab.tasks WHERE task_id=$1",
            task_id,
        )
        return None if row is None else StateSnapshot(State(row["estado"]), row["state_version"])

    async def transition(
        self,
        task_id: UUID,
        from_state: StateSnapshot,
        to_state: State,
        reason_code: str,
        reason: str,
    ) -> bool:
        change = transition(
            task_id, from_state, to_state, reason_code, reason, allowed=self.allowed
        )
        if change is None:
            return False
        async with self.pool.acquire() as conn, conn.transaction():
            await shared(conn, PAUSE_LOCK)
            await lock(conn, TASK_LOCK, task_id)
            if await paused(conn):
                return False
            changed = await _cas(conn, change)
            if changed:
                await append_in(
                    conn,
                    {
                        "type": "task.state_changed",
                        "task_id": str(task_id),
                        "to": change.target.value,
                        "state_version": change.current.version + 1,
                        "reason_code": change.reason_code,
                    },
                )
            return changed

    async def consume_state_event(
        self,
        event: Document,
        principal: Principal,
        permissions: Permissions,
    ) -> bool:
        self.schema.validate(event)
        permissions.require_event(principal, event)
        if event["event_type"] != "task.state_changed" or event["aggregate_type"] != "task":
            raise ValueError("Se requiere task.state_changed sobre una tarea")
        if event["task_id"] is None or UUID(event["task_id"]) != UUID(event["aggregate_id"]):
            raise ValueError("Agregado inconsistente")
        # TODO(v0.5): contrastar este payload de laboratorio y la versión con el contrato de Bala.
        event_id, task_id = UUID(event["event_id"]), UUID(event["task_id"])
        body = event["payload"]
        for field in ("from_state", "to_state", "reason_code", "reason"):
            if type(body.get(field)) is not str:
                raise ValueError(f"Falta el campo de transición {field}")
        change = transition(
            task_id,
            StateSnapshot(State(body["from_state"]), event["aggregate_version"] - 1),
            State(body["to_state"]),
            body["reason_code"],
            body["reason"],
            allowed=self.allowed,
        )
        digest = sha256(canonical(event))
        async with self.pool.acquire() as conn, conn.transaction():
            await shared(conn, PAUSE_LOCK)
            await shared(conn, POLICY_LOCK)
            await lock(conn, EVENT_LOCK, event_id)
            row = await conn.fetchrow(
                "SELECT payload_hash,applied FROM nucleo_lab.event_inbox WHERE event_id=$1",
                event_id,
            )
            if row is not None:
                if row["payload_hash"] != digest:
                    raise Conflict("event_id con payload distinto")
                return row["applied"] is True
            await lock(conn, TASK_LOCK, task_id)
            applied = (
                change is not None
                and not await paused(conn)
                and event["policy_version"] == await policy_version(conn)
                and await _cas(conn, change, UUID(event["project_id"]), event["mandate_version"])
            )
            await conn.execute(
                "INSERT INTO nucleo_lab.event_inbox (event_id,payload_hash,applied) VALUES ($1,$2,$3)",
                event_id,
                digest,
                applied,
            )
            if applied:
                await append_in(
                    conn,
                    {
                        "type": "task.state_changed",
                        "event_id": str(event_id),
                        "task_id": str(task_id),
                    },
                )
            return applied

    async def submit(self, request: Document, reservation: ReservaTipo) -> Submission:
        event = request["event"]
        task_id = UUID(event["task_id"])
        project_id, source_id = UUID(event["project_id"]), UUID(event["event_id"])
        approval_id = uuid5(NAMESPACE_URL, f"contexto-ii:approval:{task_id}")
        content = canonical(request)
        digest = sha256(content)
        async with self.pool.acquire() as conn, conn.transaction():
            await shared(conn, PAUSE_LOCK)
            await shared(conn, POLICY_LOCK)
            await conn.execute("SELECT nucleo_lab.lock_human_clock()")
            await lock(conn, TASK_LOCK, task_id)
            existing = await self._existing(conn, task_id, approval_id, digest)
            if existing is not None:
                return existing
            if await paused(conn):
                raise Conflict("Mandato en pausa")
            if event["policy_version"] != await policy_version(conn):
                raise Conflict("Versión de política desactualizada")
            active_mandate = await conn.fetchval("SELECT max(version) FROM nucleo_lab.mandates")
            if event["mandate_version"] != active_mandate:
                raise Conflict("Versión de mandato desactualizada")
            if not await conn.fetchval("SELECT 1 FROM nucleo_lab.projects WHERE id=$1", project_id):
                raise Conflict("Proyecto desconocido")
            if reservation is ReservaTipo.NINGUNA:
                await self._create_task(conn, event, task_id, project_id, digest)
                result_id = task_id
            else:
                now = datetime.now(UTC)
                expires = now + TTL[reservation]
                await conn.execute(
                    """INSERT INTO nucleo_lab.approval_requests
                       (approval_id,decision_id,project_id,reservation_type,payload,payload_hash,
                        estado,expires_at) VALUES ($1,$2,$3,$4,$5::jsonb,$6,$7,$8)""",
                    approval_id,
                    task_id,
                    project_id,
                    reservation.value,
                    content,
                    digest,
                    ApprovalState.PENDING.value,
                    expires,
                )
                # TODO(v0.5): contrastar el payload de approval.requested antes de publicarlo.
                event = {
                    **event,
                    "event_id": str(
                        uuid5(NAMESPACE_URL, f"contexto-ii:approval-event:{source_id}")
                    ),
                    "event_type": "approval.requested",
                    "occurred_at": now.isoformat(),
                    "causation_id": str(source_id),
                    "aggregate_type": "approval",
                    "aggregate_id": str(approval_id),
                    "task_id": None,
                    "payload": {
                        "approval_id": str(approval_id),
                        "decision_id": str(task_id),
                        "reservation_type": reservation.value,
                        "payload_hash": digest,
                        "expires_at": expires.isoformat(),
                    },
                }
                self.schema.validate(event)
                result_id = approval_id
            await conn.execute(
                """INSERT INTO nucleo_lab.event_outbox (event_id,source_id,body)
                   VALUES ($1,$2,$3::jsonb)""",
                UUID(event["event_id"]),
                source_id,
                canonical(event),
            )
            await append_in(
                conn,
                {
                    "type": event["event_type"],
                    "event_id": event["event_id"],
                    "task_id": str(task_id),
                    "payload_hash": digest,
                },
            )
            return Submission(result_id, task_id, reservation)

    async def _existing(
        self,
        conn: Connection,
        task_id: UUID,
        approval_id: UUID,
        digest: str,
    ) -> Submission | None:
        row = await conn.fetchrow(
            "SELECT payload_hash FROM nucleo_lab.tasks WHERE task_id=$1",
            task_id,
        )
        if row is not None:
            if row["payload_hash"] != digest:
                raise Conflict("task_id con payload distinto")
            return Submission(task_id, task_id, ReservaTipo.NINGUNA)
        row = await conn.fetchrow(
            "SELECT payload_hash,reservation_type FROM nucleo_lab.approval_requests "
            "WHERE approval_id=$1",
            approval_id,
        )
        if row is None:
            return None
        if row["payload_hash"] != digest:
            raise Conflict("approval_id con payload distinto")
        return Submission(approval_id, task_id, ReservaTipo(row["reservation_type"]))

    async def _create_task(
        self,
        conn: Connection,
        event: Document,
        task_id: UUID,
        project_id: UUID,
        digest: str,
        initial: State = State.CREATED,
    ) -> None:
        ref = event["payload"]["spec_ref"]
        artifact = UUID(ref["artifact_id"])
        fields = (ref["sha256"], ref["media_type"], ref["size_bytes"])
        await conn.execute(
            """INSERT INTO nucleo_lab.artifact_refs (artifact_id,sha256,media_type,size_bytes)
               VALUES ($1,$2,$3,$4) ON CONFLICT (artifact_id) DO NOTHING""",
            artifact,
            *fields,
        )
        row = await conn.fetchrow(
            "SELECT sha256,media_type,size_bytes FROM nucleo_lab.artifact_refs WHERE artifact_id=$1",
            artifact,
        )
        if row is None or tuple(row) != fields:
            raise Conflict("artifact_id con contenido distinto")
        await conn.execute(
            """INSERT INTO nucleo_lab.tasks
               (task_id,trace_id,project_id,mandate_version,policy_version,spec_ref,estado,payload_hash)
               VALUES ($1,$2,$3,$4,$5,$6,$8,$7)""",
            task_id,
            UUID(event["trace_id"]),
            project_id,
            event["mandate_version"],
            event["policy_version"],
            artifact,
            digest,
            initial.value,
        )

    async def kill_switch(self, value: bool) -> int:
        async with self.pool.acquire() as conn, conn.transaction():
            await exclusive(conn, PAUSE_LOCK)
            await conn.execute("UPDATE nucleo_lab.mandates SET paused=$1", value)
            if not value:
                await append_in(conn, {"type": "mandate.pause", "paused": False})
                return 0
            # Regla explícita del extracto. Las tareas terminales permanecen terminales.
            rows = await conn.fetch(
                """WITH prior AS (
                    SELECT task_id,state_version FROM nucleo_lab.tasks
                    WHERE estado NOT IN ('ACCEPTED','ABANDONED','BLOCKED')
                )
                UPDATE nucleo_lab.tasks t
                SET estado='BLOCKED', state_version=t.state_version+1,
                    reason_code='MANDATE_PAUSED', reason='Mandato en pausa'
                FROM prior p WHERE t.task_id=p.task_id AND t.state_version=p.state_version
                RETURNING t.task_id"""
            )
            await append_in(
                conn, {"type": "mandate.pause", "paused": True, "blocked_tasks": len(rows)}
            )
            return len(rows)

    async def block_unknown(self, task_id: UUID) -> bool:
        async with self.pool.acquire() as conn, conn.transaction():
            await shared(conn, PAUSE_LOCK)
            await lock(conn, TASK_LOCK, task_id)
            row = await conn.fetchrow(
                """SELECT t.estado,t.state_version FROM nucleo_lab.tasks t WHERE t.task_id=$1
                   AND EXISTS (
                       SELECT FROM nucleo_lab.actions a
                       JOIN nucleo_lab.effect_receipts e USING (action_id)
                       WHERE a.task_id=t.task_id AND e.status='UNKNOWN'
                   )""",
                task_id,
            )
            if row is None:
                return False
            snapshot = StateSnapshot(State(row["estado"]), row["state_version"])
            if snapshot.state is State.BLOCKED:
                return True
            for target in (State.RECONCILING, State.BLOCKED):
                if target is snapshot.state:
                    continue
                change = transition(
                    task_id,
                    snapshot,
                    target,
                    "EFFECT_UNKNOWN",
                    "Efecto pendiente de conciliación",
                    allowed=self.allowed,
                )
                if change is None or not await _cas(conn, change):
                    raise Conflict("La FSM no permite bloquear el efecto incierto")
                snapshot = StateSnapshot(target, snapshot.version + 1)
            await append_in(
                conn,
                {
                    "type": "effect.unknown",
                    "task_id": str(task_id),
                    "state_version": snapshot.version,
                },
            )
            return True
````

---

## ANEXO: adapters/postgres_approval.py
Commit: 3f7308c575cad08fdf01e5fbaf095960c79a9259; blob: 2c7c1490419fa0ff5ea169d9da7579bb33c87b33.

````
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from typing import cast
from uuid import UUID

from asyncpg import Pool, Record

from core.approval import ApprovalState
from core.data import Conflict, Document, canonical, sha256


@dataclass(frozen=True)
class Approval:
    id: UUID
    payload: Document
    payload_hash: str
    state: ApprovalState
    expires_at: datetime

    def checked_payload(self) -> str:
        text = canonical(self.payload)
        if sha256(text) != self.payload_hash:
            raise Conflict("Payload almacenado no coincide con su hash")
        return text


def _read(row: Record) -> Approval:
    return Approval(
        UUID(str(row["approval_id"])),
        cast(Document, json.loads(row["payload"])),
        str(row["payload_hash"]),
        ApprovalState(row["estado"]),
        cast(datetime, row["expires_at"]),
    )


class ApprovalQueue:
    """Usar únicamente con la identidad policy. Intake sigue a cargo de PostgresStore."""

    def __init__(self, pool: Pool) -> None:
        self.pool = pool

    async def get(self, approval_id: UUID) -> Approval | None:
        row = await self.pool.fetchrow(
            "SELECT * FROM nucleo_lab.approval_requests WHERE approval_id=$1", approval_id
        )
        return None if row is None else _read(row)

    async def pending(self) -> list[Approval]:
        rows = await self.pool.fetch(
            """SELECT * FROM nucleo_lab.approval_requests
               WHERE estado='PENDING' AND expires_at>nucleo_lab.approval_clock(created_at)
               ORDER BY expires_at,approval_id"""
        )
        return [_read(row) for row in rows]

    async def decide(
        self, approval_id: UUID, expected_hash: str, decision: ApprovalState, actor: str
    ) -> ApprovalState:
        if decision not in (ApprovalState.APPROVED, ApprovalState.REJECTED):
            raise ValueError("Decisión humana inválida")
        if not actor or len(actor) > 128 or actor.startswith("system:"):
            raise ValueError("Actor inválido")
        return await self._resolve(approval_id, expected_hash, decision, actor)

    async def _resolve(
        self, approval_id: UUID, expected_hash: str, decision: ApprovalState, actor: str
    ) -> ApprovalState:
        item = await self.get(approval_id)
        if item is None or item.payload_hash != expected_hash:
            raise Conflict("Solicitud inexistente o hash distinto")
        result = await self.pool.fetchval(
            "SELECT nucleo_lab.resolve_approval($1,$2,$3,$4,$5)",
            approval_id,
            expected_hash,
            item.checked_payload(),
            decision.value,
            actor,
        )
        if result not in {state.value for state in ApprovalState}:
            raise Conflict(f"Decisión no aplicada: {result}")
        return ApprovalState(result)

    async def expire_due(self) -> int:
        rows = await self.pool.fetch(
            """SELECT approval_id,payload_hash FROM nucleo_lab.approval_requests
               WHERE estado='PENDING' AND expires_at<=nucleo_lab.approval_clock(created_at)
               ORDER BY expires_at,approval_id LIMIT 100"""
        )
        count = 0
        for row in rows:
            try:
                result = await self._resolve(
                    UUID(str(row["approval_id"])),
                    str(row["payload_hash"]),
                    ApprovalState.EXPIRED,
                    "system:expiry",
                )
            except Conflict:
                continue
            count += int(result is ApprovalState.EXPIRED)
        return count

    async def digest(self) -> dict[str, int]:
        # Pendientes actuales y resoluciones del día en el huso ya utilizado por presupuesto.
        rows = await self.pool.fetch(
            """SELECT estado,count(*) AS total FROM nucleo_lab.approval_requests
               WHERE (estado='PENDING' AND expires_at>nucleo_lab.approval_clock(created_at))
                  OR (resolved_at AT TIME ZONE 'America/Mexico_City')::date =
                     (clock_timestamp() AT TIME ZONE 'America/Mexico_City')::date
               GROUP BY estado"""
        )
        return {str(row["estado"]): int(row["total"]) for row in rows}

    async def note_activity(self, at: datetime) -> bool:
        return bool(await self.pool.fetchval("SELECT nucleo_lab.record_human_activity($1)", at))

    async def notices(self) -> list[tuple[UUID, str]]:
        rows = await self.pool.fetch(
            """SELECT approval_id,body FROM nucleo_lab.resume_notices
               WHERE sent_at IS NULL ORDER BY approval_id LIMIT 100"""
        )
        return [(UUID(str(row["approval_id"])), str(row["body"])) for row in rows]

    async def mark_notice(self, approval_id: UUID) -> None:
        await self.pool.execute(
            """UPDATE nucleo_lab.resume_notices SET sent_at=clock_timestamp()
               WHERE approval_id=$1 AND sent_at IS NULL""", approval_id,
        )
````

---

## ANEXO: adapters/postgres_resume.py
Commit: 3f7308c575cad08fdf01e5fbaf095960c79a9259; blob: ec03350c29e4a51edb895e8ba139428353cfa205.

````
"""Explicitly opt-in lab resumption; no Bala/tool calls in this module."""
from __future__ import annotations

import argparse
import asyncio
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import cast
from uuid import NAMESPACE_URL, UUID, uuid5

import asyncpg
from asyncpg import Connection, Pool, Record

from adapters.postgres_budget import PostgresBudget
from adapters.postgres_common import (
    PAUSE_LOCK,
    POLICY_LOCK,
    TASK_LOCK,
    lock,
    paused,
    policy_version,
    shared,
)
from adapters.postgres_log import append_in
from adapters.postgres_store import PostgresStore, _cas
from config.lab import LAB_TRANSITIONS
from config.policy import load_permissions
from config.settings import Settings
from core.budget import BudgetUnavailable, InsufficientBudget, money
from core.data import Conflict, Document, canonical, sha256
from core.fsm import State, StateSnapshot, transition
from core.permissions import Permissions
from validators.schema import Schema202012


class PostgresResume:
    def __init__(self, store: PostgresStore, budget: PostgresBudget, permissions: Permissions) -> None:
        self.store, self.budget, self.permissions = store, budget, permissions
        self.pool: Pool = store.pool

    async def resume_next(self) -> bool:
        row = await self.pool.fetchrow(
            """SELECT approval_id FROM nucleo_lab.approval_requests
               WHERE estado='APPROVED'
                 AND NOT nucleo_lab.human_absent()
                 AND NOT (SELECT COALESCE(bool_or(paused),TRUE) FROM nucleo_lab.mandates)
               ORDER BY resolved_at,approval_id LIMIT 1"""
        )
        if row is None:
            return False
        result = await self.resume(cast(UUID, row["approval_id"]))
        return result not in ("PAUSED", "ABSENT", "NOT_APPROVED")

    async def resume(self, approval_id: UUID, candidate: Document | None = None) -> str:
        async with self.pool.acquire() as conn, conn.transaction():
            await shared(conn, PAUSE_LOCK)
            await shared(conn, POLICY_LOCK)
            await conn.execute("SELECT nucleo_lab.lock_human_clock()")
            r = await conn.fetchrow("SELECT * FROM nucleo_lab.lock_resume($1)", approval_id)
            if r is None:
                return "NOT_APPROVED"
            if r["estado"] == "CONSUMED":
                return "CONSUMED"
            if r["estado"] != "APPROVED":
                return "NOT_APPROVED"
            if await paused(conn):
                return "PAUSED"
            if await conn.fetchval("SELECT nucleo_lab.human_absent()"):
                return "ABSENT"
            task_id = cast(UUID, r["decision_id"])
            project_id = cast(UUID, r["project_id"])
            await lock(conn, TASK_LOCK, task_id)
            original = await conn.fetchrow(
                """SELECT o.payload,o.payload_hash,d.payload_hash AS decided_hash,d.decision
                   FROM nucleo_lab.approval_originals o
                   JOIN nucleo_lab.approval_decisions d USING (approval_id)
                   WHERE o.approval_id=$1""", approval_id,
            )
            if original is None:
                await self._invalidate(conn, r, "ORIGINAL_MISSING")
                return "SUPERSEDED"
            request = cast(Document, json.loads(original["payload"]))
            encoded = canonical(request)
            digest = sha256(encoded)
            if digest != original["payload_hash"] or digest != original["decided_hash"]:
                await self._invalidate(conn, r, "ORIGINAL_INTEGRITY")
                return "SUPERSEDED"
            if original["decision"] != "APPROVED":
                await self._invalidate(conn, r, "DECISION_INVALID")
                return "SUPERSEDED"
            event = cast(Document, request["event"])
            self.store.schema.validate(event)
            if UUID(event["task_id"]) != task_id or UUID(event["project_id"]) != project_id:
                await self._invalidate(conn, r, "IDENTITY_MISMATCH")
                return "SUPERSEDED"
            current = await conn.fetchrow(
                "SELECT * FROM nucleo_lab.tasks WHERE task_id=$1", task_id
            )
            if current is None:
                await self.store._create_task(
                    conn, event, task_id, project_id, digest, State.WAITING_APPROVAL
                )
                snapshot = StateSnapshot(State.WAITING_APPROVAL, 1)
            else:
                snapshot = StateSnapshot(State(current["estado"]), current["state_version"])
                if snapshot.state is not State.WAITING_APPROVAL:
                    await self._invalidate(conn, r, "TASK_STATE_CONFLICT")
                    return "SUPERSEDED"
            active_mandate = await conn.fetchval("SELECT max(version) FROM nucleo_lab.mandates")
            active_policy = await policy_version(conn)
            body = event["payload"]
            if (
                digest != r["payload_hash"]
                or canonical(cast(Document, json.loads(r["payload"]))) != encoded
                or (candidate is not None and canonical(candidate) != encoded)
                or event["mandate_version"] != active_mandate
                or event["policy_version"] != active_policy
                or self.permissions.version != active_policy
                or (current is not None and (
                    current["payload_hash"], current["mandate_version"], current["policy_version"],
                    current["project_id"], current["spec_ref"]
                ) != (digest, event["mandate_version"], event["policy_version"],
                      project_id, UUID(body["spec_ref"]["artifact_id"])))
            ):
                return await self._fail(conn, r, snapshot, State.CORRECTING, "APPROVAL_STALE")
            if (
                r["expires_at"] <= await conn.fetchval(
                    "SELECT nucleo_lab.approval_clock($1)", r["created_at"]
                )
                or datetime.fromisoformat(body["deadline"]) <= datetime.now(UTC)
            ):
                return await self._fail(conn, r, snapshot, State.BLOCKED, "APPROVAL_EXPIRED")
            action = body.get("resume_action")
            if not isinstance(action, dict) or action.get("capability") != "lab.record":
                return await self._fail(conn, r, snapshot, State.CORRECTING, "ACTION_NOT_BOUND")
            if (
                not self.permissions.allows("lab.record", "executor")
                or not await conn.fetchval(
                    "SELECT enabled FROM nucleo_lab.capability_registry WHERE capability='lab.record'"
                )
                or not await conn.fetchval(
                    "SELECT status='active' FROM nucleo_lab.projects WHERE id=$1", project_id
                )
                or body["dependency_ids"]
            ):
                return await self._fail(conn, r, snapshot, State.BLOCKED, "POLICY_OR_DEPENDENCY")
            cost = money(body["cost_ceiling"]["minor_units"])
            if body["cost_ceiling"]["currency"] != "MXN":
                return await self._fail(conn, r, snapshot, State.CORRECTING, "CURRENCY_INVALID")
            action_id = uuid5(NAMESPACE_URL, f"contexto-ii:resume:{approval_id}")
            if cost:
                try:
                    async with conn.transaction():
                        await self.budget.reservar(
                            project_id, cost, action_id, task_id=task_id, connection=conn
                        )
                except (InsufficientBudget, BudgetUnavailable):
                    return await self._fail(
                        conn, r, snapshot, State.BLOCKED, "INSUFFICIENT_BUDGET"
                    )
            action_text = canonical(cast(Document, action["payload"]))
            await conn.execute(
                """INSERT INTO nucleo_lab.actions
                   (action_id,task_id,capability,effect_key,cost_ceiling,payload_hash,
                    approval_id,payload) VALUES ($1,$2,'lab.record',$3,$4,$5,$6,$7::jsonb)""",
                action_id, task_id, f"resume:{approval_id}", cost,
                sha256(action_text), approval_id, action_text,
            )
            await self._move(conn, task_id, snapshot, State.READY, "APPROVAL_REVALIDATED")
            await conn.execute(
                "SELECT nucleo_lab.finish_resume($1,$2,$3,$4)",
                approval_id, action_id, encoded, action_text,
            )
            await append_in(conn, {
                "type": "approval.consumed", "approval_id": str(approval_id),
                "task_id": str(task_id), "action_id": str(action_id), "payload_hash": digest,
            })
            return "READY"

    async def _move(
        self, conn: Connection, task_id: UUID, snapshot: StateSnapshot, target: State, reason: str,
    ) -> None:
        change = transition(
            task_id, snapshot, target, reason, reason, allowed=self.store.allowed
        )
        if change is None or not await _cas(conn, change):
            raise Conflict("Transición de reanudación no permitida")

    async def _invalidate(self, conn: Connection, row: Record, reason: str) -> None:
        approval_id = cast(UUID, row["approval_id"])
        await conn.execute("SELECT nucleo_lab.invalidate_resume($1)", approval_id)
        await conn.execute(
            "INSERT INTO nucleo_lab.resume_notices(approval_id,body) VALUES($1,$2)",
            approval_id, f"LAB — solicitud {approval_id}: {reason}. Sin despacho.",
        )
        await append_in(conn, {
            "type": "approval.superseded", "approval_id": str(approval_id), "reason_code": reason,
        })

    async def _fail(
        self, conn: Connection, row: Record, snapshot: StateSnapshot, target: State, reason: str,
    ) -> str:
        task_id = cast(UUID, row["decision_id"])
        await self._move(conn, task_id, snapshot, target, reason)
        await self._invalidate(conn, row, reason)
        await append_in(conn, {
            "type": "task.state_changed", "task_id": str(task_id),
            "to": target.value, "reason_code": reason, "state_version": snapshot.version + 1,
        })
        return target.value


async def run(once: bool) -> None:
    settings = Settings()
    root = Path(__file__).resolve().parent.parent
    schema = Schema202012(root / "schemas/event-bus.schema.json")
    permissions = load_permissions(root / "config/permissions.yaml")
    async with asyncpg.create_pool(settings.pg_url("core"), min_size=1, max_size=4) as pool:
        worker = PostgresResume(PostgresStore(pool, LAB_TRANSITIONS, schema),
                                PostgresBudget(pool), permissions)
        while True:
            worked = await worker.resume_next()
            if once:
                return
            if not worked:
                await asyncio.sleep(2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Reanudación explícita de laboratorio")
    parser.add_argument("--lab-resume", action="store_true")
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    if not args.lab_resume:
        parser.error("Se requiere --lab-resume; no habilita despacho")
    asyncio.run(run(args.once))
````

---

## ANEXO: adapters/postgres_execution.py
Commit: 3f7308c575cad08fdf01e5fbaf095960c79a9259; blob: 8717ada34289c8b12090bb724beeee96eb436619.

````
from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import timedelta
from typing import cast
from uuid import UUID, uuid4

from asyncpg import Connection, Pool

from adapters.postgres_budget import confirm, expose
from adapters.postgres_common import (
    PAUSE_LOCK,
    POLICY_LOCK,
    TASK_LOCK,
    lock,
    paused,
    policy_version,
    shared,
)
from core.budget import InsufficientBudget
from core.data import Conflict, Document, canonical, sha256
from core.permissions import Permissions
from interfaces.ports import BalaClient, Effect


class Fenced(Conflict):
    """El intento ya no está autorizado a escribir."""


@dataclass(frozen=True)
class Lease:
    task_id: UUID
    attempt_id: UUID
    worker: str
    fence: int


@dataclass(frozen=True)
class Dispatch:
    effect: Effect
    created: bool
    receipt: Document | None


async def _valid(conn: Connection, lease: Lease) -> None:
    row = await conn.fetchrow(
        """SELECT fence,attempt_id,worker,lease_until>clock_timestamp() AS live
           FROM nucleo_lab.task_attempts WHERE task_id=$1 ORDER BY fence DESC LIMIT 1""",
        lease.task_id,
    )
    if (
        row is None
        or not row["live"]
        or (row["fence"], row["attempt_id"], row["worker"])
        != (
            lease.fence,
            lease.attempt_id,
            lease.worker,
        )
    ):
        raise Fenced("El fence no corresponde al lease vigente")


class PostgresPolicy:
    def __init__(self, pool: Pool) -> None:
        self.pool = pool

    async def authorize(self, action_id: UUID, version: int, payload_hash: str) -> None:
        async with self.pool.acquire() as conn, conn.transaction():
            await shared(conn, POLICY_LOCK)
            if version != await policy_version(conn):
                raise PermissionError("Política desactualizada")
            bound = await conn.fetchval(
                "SELECT payload_hash FROM nucleo_lab.actions WHERE action_id=$1",
                action_id,
            )
            if bound != payload_hash:
                raise PermissionError("La acción no coincide con el hash autorizado")
            await conn.execute(
                """INSERT INTO nucleo_lab.authorizations (action_id,policy_version,payload_hash)
                   VALUES ($1,$2,$3) ON CONFLICT DO NOTHING""",
                action_id,
                version,
                payload_hash,
            )


class PostgresExecution:
    def __init__(self, pool: Pool, permissions: Permissions) -> None:
        self.pool = pool
        self.permissions = permissions

    async def acquire(
        self,
        task_id: UUID,
        worker: str,
        ttl: timedelta,
        *,
        reconcile: bool = False,
    ) -> Lease:
        if not worker or ttl <= timedelta():
            raise ValueError("El lease requiere worker y TTL positivo")
        async with self.pool.acquire() as conn, conn.transaction():
            await shared(conn, PAUSE_LOCK)
            await lock(conn, TASK_LOCK, task_id)
            task_state = await conn.fetchval(
                "SELECT estado FROM nucleo_lab.tasks WHERE task_id=$1",
                task_id,
            )
            allowed = {"RUNNING", "RECONCILING", "BLOCKED"} if reconcile else {"RUNNING"}
            if task_state not in allowed or (not reconcile and await paused(conn)):
                raise Fenced("La tarea no admite este lease")
            last = await conn.fetchrow(
                """SELECT fence,lease_until>clock_timestamp() AS live
                   FROM nucleo_lab.task_attempts WHERE task_id=$1 ORDER BY fence DESC LIMIT 1""",
                task_id,
            )
            if last is not None and last["live"]:
                raise Fenced("Ya existe un lease vigente")
            fence = 1 if last is None else last["fence"] + 1
            lease = Lease(task_id, uuid4(), worker, fence)
            await conn.execute(
                """INSERT INTO nucleo_lab.task_attempts
                   (task_id,fence,attempt_id,worker,lease_until)
                   VALUES ($1,$2,$3,$4,clock_timestamp()+$5::interval)""",
                task_id,
                fence,
                lease.attempt_id,
                worker,
                ttl,
            )
            return lease

    async def renew(self, lease: Lease, ttl: timedelta) -> None:
        if ttl <= timedelta():
            raise ValueError("TTL debe ser positivo")
        async with self.pool.acquire() as conn, conn.transaction():
            await lock(conn, TASK_LOCK, lease.task_id)
            await _valid(conn, lease)
            # La condición de tiempo se repite para cubrir una expiración en el propio UPDATE.
            applied = await conn.fetchval(
                """UPDATE nucleo_lab.task_attempts SET lease_until=clock_timestamp()+$3::interval
                   WHERE task_id=$1 AND fence=$2 AND lease_until>clock_timestamp()
                   RETURNING fence""",
                lease.task_id,
                lease.fence,
                ttl,
            )
            if applied is None:
                raise Fenced("El lease venció antes de renovarse")

    async def claim(self, lease: Lease, action_id: UUID, payload: Document) -> Dispatch:
        digest = sha256(canonical(payload))
        async with self.pool.acquire() as conn, conn.transaction():
            await shared(conn, PAUSE_LOCK)
            await shared(conn, POLICY_LOCK)
            await lock(conn, TASK_LOCK, lease.task_id)
            await _valid(conn, lease)
            row = await conn.fetchrow(
                """SELECT a.*, t.estado AS task_state, t.mandate_version, t.policy_version AS task_policy,
                          c.enabled
                   FROM nucleo_lab.actions a JOIN nucleo_lab.tasks t USING (task_id)
                   JOIN nucleo_lab.capability_registry c USING (capability)
                   WHERE a.action_id=$1 AND a.task_id=$2""",
                action_id,
                lease.task_id,
            )
            if row is None or digest != row["payload_hash"]:
                raise PermissionError("Acción o payload sin autorización")
            prior = await self._read_receipt(conn, action_id)
            if prior is not None:
                effect = Effect(
                    action_id,
                    row["effect_key"],
                    prior["fence"],
                    prior["policy_version"],
                    payload,
                    digest,
                )
                return Dispatch(effect, False, self._body(prior["receipt"]))
            version = await policy_version(conn)
            if row["task_state"] != "RUNNING" or await paused(conn):
                raise PermissionError("La tarea o el mandato no permiten despachar")
            if (
                not row["enabled"]
                or (row["approval_id"] is not None and (
                    row["estado"] != "AUTHORIZED"
                    or row["mandate_version"] != await conn.fetchval(
                        "SELECT max(version) FROM nucleo_lab.mandates"
                    )
                    or row["task_policy"] != version
                ))
                or version != self.permissions.version
                or not self.permissions.allows(row["capability"], "executor")
                or not await conn.fetchval(
                    """SELECT 1 FROM nucleo_lab.authorizations
                       WHERE action_id=$1 AND policy_version=$2 AND payload_hash=$3""",
                    action_id,
                    version,
                    digest,
                )
            ):
                raise PermissionError("La autorización no corresponde a la política activa")

            if row["cost_ceiling"]:
                entry = await self._reservation(conn, action_id, lease.task_id, row["cost_ceiling"])
                await expose(conn, entry)
            await _valid(conn, lease)
            await conn.execute(
                """INSERT INTO nucleo_lab.effect_receipts
                   (effect_key,action_id,fence,policy_version,status) VALUES ($1,$2,$3,$4,'UNKNOWN')""",
                row["effect_key"],
                action_id,
                lease.fence,
                version,
            )
            return Dispatch(
                Effect(action_id, row["effect_key"], lease.fence, version, payload, digest),
                True,
                None,
            )

    async def lookup(self, lease: Lease, action_id: UUID, payload: Document) -> Dispatch:
        digest = sha256(canonical(payload))
        async with self.pool.acquire() as conn, conn.transaction():
            await lock(conn, TASK_LOCK, lease.task_id)
            await _valid(conn, lease)
            row = await conn.fetchrow(
                """SELECT e.*,a.payload_hash FROM nucleo_lab.effect_receipts e
                   JOIN nucleo_lab.actions a USING (action_id)
                   WHERE a.action_id=$1 AND a.task_id=$2""",
                action_id,
                lease.task_id,
            )
            if row is None or row["payload_hash"] != digest:
                raise Conflict("El efecto no existe o el payload no coincide")
            effect = Effect(
                action_id, row["effect_key"], row["fence"], row["policy_version"], payload, digest
            )
            return Dispatch(effect, False, self._body(row["receipt"]))

    async def settle(self, lease: Lease, effect: Effect, receipt: Document) -> Document:
        if receipt.get("status") != "CONFIRMED" or (
            receipt.get("effect_key"),
            receipt.get("payload_hash"),
        ) != (effect.effect_key, effect.payload_hash):
            raise Conflict("Acuse no vinculante: el efecto conserva UNKNOWN")
        actual = receipt.get("cost_minor")
        if type(actual) is not int or actual < 0:
            raise Conflict("El recibo debe indicar el costo real en centavos")
        async with self.pool.acquire() as conn, conn.transaction():
            await lock(conn, TASK_LOCK, lease.task_id)
            await _valid(conn, lease)
            row = await conn.fetchrow(
                """SELECT e.*,a.cost_ceiling,a.payload_hash FROM nucleo_lab.effect_receipts e
                   JOIN nucleo_lab.actions a USING (action_id)
                   WHERE e.effect_key=$1 AND a.action_id=$2 AND a.task_id=$3""",
                effect.effect_key,
                effect.action_id,
                lease.task_id,
            )
            if row is None or (row["fence"], row["policy_version"], row["payload_hash"]) != (
                effect.fence,
                effect.policy_version,
                effect.payload_hash,
            ):
                raise Conflict("Recibo sin despacho correspondiente")
            existing = self._body(row["receipt"])
            if existing is not None:
                if canonical(existing) != canonical(receipt):
                    raise Conflict("Acuse distinto para el mismo efecto")
                return existing
            if actual > row["cost_ceiling"]:
                raise InsufficientBudget("Costo real mayor que el autorizado")
            if row["cost_ceiling"]:
                reservation = await self._reservation(
                    conn, effect.action_id, lease.task_id, row["cost_ceiling"]
                )
                await confirm(conn, reservation, actual, from_receipt=True)
            await _valid(conn, lease)
            await conn.execute(
                """UPDATE nucleo_lab.effect_receipts SET status='CONFIRMED',receipt=$2::jsonb
                   WHERE effect_key=$1""",
                effect.effect_key,
                canonical(receipt),
            )
            return receipt

    @staticmethod
    async def _reservation(conn: Connection, action_id: UUID, task_id: UUID, cost: int) -> UUID:
        row = await conn.fetchrow(
            "SELECT reservation_id,task_id,amount FROM nucleo_lab.budget_entries WHERE action_id=$1",
            action_id,
        )
        if row is None or (row["task_id"], row["amount"]) != (task_id, cost):
            raise InsufficientBudget("El efecto carece de retención vinculada")
        return cast(UUID, row["reservation_id"])

    @staticmethod
    async def _read_receipt(conn: Connection, action_id: UUID) -> Document | None:
        row = await conn.fetchrow(
            "SELECT fence,policy_version,receipt FROM nucleo_lab.effect_receipts WHERE action_id=$1",
            action_id,
        )
        return None if row is None else dict(row)

    @staticmethod
    def _body(encoded: str | None) -> Document | None:
        return None if encoded is None else cast(Document, json.loads(encoded))


class Dispatcher:
    def __init__(self, store: PostgresExecution, bala: BalaClient) -> None:
        self.store = store
        self.bala = bala

    async def dispatch(
        self,
        lease: Lease,
        action_id: UUID,
        payload: Document,
    ) -> Document | None:
        first = await self.store.claim(lease, action_id, payload)
        if not first.created:
            return first.receipt
        # UNKNOWN ya está confirmado en PostgreSQL. El contrato de Bala debe validar
        # fence y versión al aplicar el efecto, incluso si cambian después del commit.
        receipt = await self.bala.execute(first.effect)
        return None if receipt is None else await self.store.settle(lease, first.effect, receipt)

    async def reconcile(
        self,
        lease: Lease,
        action_id: UUID,
        payload: Document,
    ) -> Document | None:
        found = await self.store.lookup(lease, action_id, payload)
        if found.receipt is not None:
            return found.receipt
        receipt = await self.bala.receipt(found.effect)
        return None if receipt is None else await self.store.settle(lease, found.effect, receipt)
````

---

## ANEXO: adapters/telegram_approval.py
Commit: 3f7308c575cad08fdf01e5fbaf095960c79a9259; blob: 79d17d15fcb26efe7aa03dc3c9fec50d12619fc1.

````
"""Gateway opt-in de laboratorio; sin llamadas Telegram al importar el módulo."""
from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import hmac
import os
from datetime import UTC, datetime
from typing import Protocol, cast
from uuid import UUID

import asyncpg
import httpx

from adapters.postgres_approval import Approval, ApprovalQueue
from config.settings import Settings
from core.approval import ApprovalState
from core.data import Conflict, Document


class Queue(Protocol):
    async def get(self, approval_id: UUID) -> Approval | None: ...
    async def pending(self) -> list[Approval]: ...
    async def expire_due(self) -> int: ...
    async def digest(self) -> dict[str, int]: ...
    async def decide(
        self, approval_id: UUID, expected_hash: str, decision: ApprovalState, actor: str
    ) -> ApprovalState: ...


class Presence(Protocol):
    async def note_activity(self, at: datetime) -> bool: ...
    async def notices(self) -> list[tuple[UUID, str]]: ...
    async def mark_notice(self, approval_id: UUID) -> None: ...


class Transport(Protocol):
    async def call(self, method: str, payload: Document) -> object: ...


class TelegramAPI:
    def __init__(self, client: httpx.AsyncClient, token: str) -> None:
        self.client = client
        self.token = token

    async def call(self, method: str, payload: Document) -> object:
        try:
            response = await self.client.post(
                f"https://api.telegram.org/bot{self.token}/{method}", json=payload
            )
            response.raise_for_status()
            data = response.json()
            if not isinstance(data, dict) or data.get("ok") is not True:
                raise ValueError("Respuesta Telegram no válida")
            return data.get("result")
        except (httpx.HTTPError, ValueError):
            # No exponer URL ni token en excepciones o logs.
            raise RuntimeError("Operación Telegram no confirmada") from None


class Gateway:
    def __init__(
        self, queue: Queue, transport: Transport, user_id: int, key: bytes,
        presence: Presence | None = None,
    ) -> None:
        if user_id <= 0 or len(key) < 32:
            raise ValueError("Se requiere usuario autorizado y clave de al menos 32 bytes")
        self.queue = queue
        self.transport = transport
        self.user_id = user_id
        self.key = key
        self.presence = presence
        self.sent: set[tuple[UUID, str]] = set()

    def callback(self, item: Approval, decision: ApprovalState) -> str:
        code = {ApprovalState.APPROVED: "A", ApprovalState.REJECTED: "R"}[decision]
        body = f"v1:{self.user_id}:{code}:{item.id.hex}:{item.payload_hash}".encode()
        tag = base64.urlsafe_b64encode(hmac.digest(self.key, body, hashlib.sha256)[:16])
        return code + item.id.hex + tag.decode().rstrip("=")

    async def send(self, text: str, **fields: object) -> None:
        await self.transport.call("sendMessage", {"chat_id": self.user_id, "text": text, **fields})

    async def notify(self) -> None:
        if self.presence is not None:
            for approval_id, notice in await self.presence.notices():
                await self.send(notice)
                await self.presence.mark_notice(approval_id)
        await self.queue.expire_due()
        pending = await self.queue.pending()
        active = {(item.id, item.payload_hash) for item in pending}
        self.sent.intersection_update(active)
        for item in pending:
            identity = (item.id, item.payload_hash)
            if identity in self.sent:
                continue
            try:
                payload = item.checked_payload()
            except Conflict:
                await self.send(f"Solicitud {item.id}: integridad inválida. Sin botones.")
                self.sent.add(identity)
                continue
            text = (
                f"Solicitud LAB {item.id}\nVence: {item.expires_at.isoformat()}\n"
                f"SHA-256: {item.payload_hash}\nPayload exacto:\n{payload}"
            )
            # No autorizar payload truncado ni enviar documentos demasiado extensos.
            if len(text.encode("utf-16-le")) // 2 > 4000:
                await self.send(f"Solicitud {item.id}: revisar localmente; payload demasiado largo.")
            else:
                await self.send(
                    text,
                    reply_markup={"inline_keyboard": [[
                        {"text": "Aprobar", "callback_data": self.callback(
                            item, ApprovalState.APPROVED)},
                        {"text": "Rechazar", "callback_data": self.callback(
                            item, ApprovalState.REJECTED)},
                    ]]},
                )
            self.sent.add(identity)

    def authorized(self, sender: object, chat: object) -> bool:
        return (
            isinstance(sender, dict) and isinstance(chat, dict)
            and type(sender.get("id")) is int and sender["id"] == self.user_id
            and sender.get("is_bot") is not True
            and type(chat.get("id")) is int and chat["id"] == self.user_id
            and chat.get("type") == "private"
        )

    async def handle(self, update: Document) -> None:
        query = update.get("callback_query")
        if isinstance(query, dict):
            message = query.get("message")
            if not isinstance(message, dict) or not self.authorized(
                query.get("from"), message.get("chat")
            ):
                return
            callback_id, data = query.get("id"), query.get("data")
            if not isinstance(callback_id, str) or not isinstance(data, str):
                return
            result = "Solicitud no aplicada"
            try:
                if len(data) != 55 or data[0] not in "AR" or not data.isascii():
                    raise ValueError("Callback inválido")
                item = await self.queue.get(UUID(hex=data[1:33]))
                decision = ApprovalState.APPROVED if data[0] == "A" else ApprovalState.REJECTED
                if item is None or not hmac.compare_digest(data, self.callback(item, decision)):
                    raise ValueError("Callback no coincide")
                state = await self.queue.decide(
                    item.id, item.payload_hash, decision, f"telegram:{self.user_id}"
                )
                result = f"Solicitud {state.value}. No implica ejecución."
            except (Conflict, ValueError):
                result = "Solicitud inválida, modificada o no aplicable."
            await self.transport.call(
                "answerCallbackQuery", {"callback_query_id": callback_id, "text": result}
            )
            await self.send(result)
            return
        message = update.get("message")
        if not isinstance(message, dict) or not self.authorized(
            message.get("from"), message.get("chat")
        ):
            return
        command = message.get("text")
        stamp = message.get("date")
        if self.presence is not None and type(stamp) is int and 0 < stamp < 4_102_444_800:
            await self.presence.note_activity(datetime.fromtimestamp(stamp, UTC))
        if command == "/present":
            await self.send("Presencia LAB recibida; las solicitudes deben revalidarse.")
            return
        if command in ("/status", "/digest"):
            await self.queue.expire_due()
            counts = await self.queue.digest()
            summary = "\n".join(f"{state.value}: {counts.get(state.value, 0)}"
                                for state in ApprovalState)
            await self.send("LAB — pendientes actuales y resoluciones de hoy:\n" + summary)
        elif command == "/pending":
            self.sent.clear()
            await self.notify()


async def run() -> None:
    settings = Settings()
    user_id = int(os.environ["NUCLEO_TELEGRAM_USER_ID"])
    token = settings.secret("telegram-token")
    key = settings.secret("telegram-callback-key").encode()
    async with asyncpg.create_pool(settings.pg_url("policy"), min_size=1, max_size=2) as pool:
        async with httpx.AsyncClient(timeout=40, trust_env=False) as client:
            api = TelegramAPI(client, token)
            queue = ApprovalQueue(pool)
            gateway = Gateway(queue, api, user_id, key, presence=queue)
            offset = 0
            while True:
                try:
                    await gateway.notify()
                    updates = await api.call("getUpdates", {
                        "offset": offset, "timeout": 15,
                        "allowed_updates": ["message", "callback_query"],
                    })
                    if not isinstance(updates, list):
                        raise RuntimeError("Actualizaciones inválidas")
                    for update in updates:
                        if isinstance(update, dict) and type(update.get("update_id")) is int:
                            await gateway.handle(cast(Document, update))
                            offset = max(offset, int(update["update_id"]) + 1)
                except RuntimeError:
                    await asyncio.sleep(5)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Gateway Telegram de laboratorio")
    parser.add_argument("--connect", action="store_true", help="Conexión real, requiere autorización")
    args = parser.parse_args()
    if not args.connect:
        parser.error("Sin --connect no se establece conexión")
    asyncio.run(run())
````

---

## ANEXO: migrations/versions/0001_nucleo_lab.sql
Commit: 3f7308c575cad08fdf01e5fbaf095960c79a9259; blob: f1e8f0cbc74a79578089812955b3aa4e5b0f2a48.

````
CREATE EXTENSION IF NOT EXISTS vector
-- statement
CREATE SCHEMA nucleo_lab
-- statement
REVOKE ALL ON SCHEMA nucleo_lab FROM PUBLIC
-- statement
CREATE TABLE nucleo_lab.projects (
    id UUID PRIMARY KEY,
    name TEXT NOT NULL,
    objective TEXT NOT NULL,
    status TEXT NOT NULL,
    autonomous_budget_mxn NUMERIC(6,2) NOT NULL CHECK (autonomous_budget_mxn BETWEEN 0 AND 300),
    autonomous_task_budget_mxn NUMERIC(6,2) NOT NULL
        CHECK (autonomous_task_budget_mxn BETWEEN 0 AND 50)
)
-- statement
CREATE TABLE nucleo_lab.mandates (
    version INTEGER PRIMARY KEY CHECK (version > 0),
    paused BOOLEAN NOT NULL DEFAULT FALSE
)
-- statement
CREATE TABLE nucleo_lab.policy_versions (
    version INTEGER PRIMARY KEY CHECK (version > 0),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp()
)
-- statement
CREATE FUNCTION nucleo_lab.serialize_policy() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM pg_advisory_xact_lock(80212::bigint);
    RETURN NEW;
END;
$$
-- statement
CREATE TRIGGER policy_serialization BEFORE INSERT ON nucleo_lab.policy_versions
FOR EACH ROW EXECUTE FUNCTION nucleo_lab.serialize_policy()
-- statement
CREATE TABLE nucleo_lab.capability_registry (
    capability TEXT PRIMARY KEY,
    enabled BOOLEAN NOT NULL DEFAULT TRUE
)
-- statement
CREATE TABLE nucleo_lab.artifact_refs (
    artifact_id UUID PRIMARY KEY,
    sha256 TEXT NOT NULL CHECK (sha256 ~ '^[a-f0-9]{64}$'),
    media_type TEXT NOT NULL,
    size_bytes BIGINT NOT NULL CHECK (size_bytes >= 0)
)
-- statement
CREATE TABLE nucleo_lab.tasks (
    task_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    trace_id UUID NOT NULL,
    project_id UUID NOT NULL REFERENCES nucleo_lab.projects(id),
    mandate_version INTEGER NOT NULL REFERENCES nucleo_lab.mandates(version),
    policy_version INTEGER NOT NULL REFERENCES nucleo_lab.policy_versions(version),
    spec_ref UUID NOT NULL REFERENCES nucleo_lab.artifact_refs(artifact_id),
    estado TEXT NOT NULL CHECK (estado IN (
        'CREATED','READY','ASSIGNED','RUNNING','WAITING_APPROVAL','RECONCILING',
        'VERIFYING','CORRECTING','BLOCKED','ACCEPTED','ABANDONED'
    )),
    state_version INTEGER NOT NULL DEFAULT 1 CHECK (state_version > 0),
    assigned_agent TEXT,
    cost_accumulated BIGINT NOT NULL DEFAULT 0 CHECK (cost_accumulated >= 0),
    reason_code TEXT,
    reason TEXT,
    payload_hash TEXT NOT NULL CHECK (payload_hash ~ '^[a-f0-9]{64}$'),
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (task_id, project_id)
)
-- statement
CREATE TABLE nucleo_lab.task_attempts (
    task_id UUID NOT NULL REFERENCES nucleo_lab.tasks(task_id),
    fence BIGINT NOT NULL CHECK (fence > 0),
    attempt_id UUID NOT NULL UNIQUE,
    worker TEXT NOT NULL,
    lease_until TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (task_id, fence)
)
-- statement
CREATE TABLE nucleo_lab.actions (
    action_id UUID PRIMARY KEY,
    task_id UUID NOT NULL REFERENCES nucleo_lab.tasks(task_id),
    capability TEXT NOT NULL REFERENCES nucleo_lab.capability_registry(capability),
    effect_key TEXT NOT NULL UNIQUE CHECK (effect_key <> ''),
    cost_ceiling BIGINT NOT NULL CHECK (cost_ceiling BETWEEN 0 AND 5000),
    payload_hash TEXT NOT NULL CHECK (payload_hash ~ '^[a-f0-9]{64}$'),
    UNIQUE (action_id, payload_hash),
    UNIQUE (action_id, effect_key)
)
-- statement
CREATE TABLE nucleo_lab.authorizations (
    action_id UUID NOT NULL,
    policy_version INTEGER NOT NULL REFERENCES nucleo_lab.policy_versions(version),
    payload_hash TEXT NOT NULL,
    PRIMARY KEY (action_id, policy_version),
    FOREIGN KEY (action_id, payload_hash)
        REFERENCES nucleo_lab.actions(action_id, payload_hash)
)
-- statement
CREATE TABLE nucleo_lab.effect_receipts (
    effect_key TEXT PRIMARY KEY,
    action_id UUID NOT NULL UNIQUE,
    fence BIGINT NOT NULL CHECK (fence > 0),
    policy_version INTEGER NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('UNKNOWN','CONFIRMED')),
    receipt JSONB,
    CHECK ((status = 'CONFIRMED') = (receipt IS NOT NULL)),
    FOREIGN KEY (action_id, effect_key) REFERENCES nucleo_lab.actions(action_id, effect_key),
    FOREIGN KEY (action_id, policy_version)
        REFERENCES nucleo_lab.authorizations(action_id, policy_version)
)
-- statement
CREATE TABLE nucleo_lab.budget_accounts (
    project_id UUID NOT NULL REFERENCES nucleo_lab.projects(id),
    period DATE NOT NULL CHECK (EXTRACT(DAY FROM period) = 1),
    autorizado BIGINT NOT NULL CHECK (autorizado BETWEEN 0 AND 30000),
    confirmado BIGINT NOT NULL DEFAULT 0 CHECK (confirmado >= 0),
    exposicion BIGINT NOT NULL DEFAULT 0 CHECK (exposicion BETWEEN 0 AND 10000),
    retenciones BIGINT NOT NULL DEFAULT 0 CHECK (retenciones >= 0),
    CHECK (confirmado + exposicion + retenciones <= autorizado),
    PRIMARY KEY (project_id, period)
)
-- statement
CREATE TABLE nucleo_lab.budget_entries (
    reservation_id UUID PRIMARY KEY,
    project_id UUID NOT NULL,
    period DATE NOT NULL,
    task_id UUID,
    action_id UUID NOT NULL UNIQUE,
    amount BIGINT NOT NULL CHECK (amount > 0),
    actual BIGINT CHECK (actual BETWEEN 0 AND amount),
    status TEXT NOT NULL CHECK (status IN ('HELD','EXPOSED','CONFIRMED','RELEASED')),
    CHECK ((status = 'CONFIRMED') = (actual IS NOT NULL)),
    FOREIGN KEY (project_id, period) REFERENCES nucleo_lab.budget_accounts(project_id, period),
    FOREIGN KEY (task_id, project_id) REFERENCES nucleo_lab.tasks(task_id, project_id)
)
-- statement
CREATE INDEX budget_entries_task ON nucleo_lab.budget_entries (task_id)
-- statement
CREATE TABLE nucleo_lab.approval_requests (
    approval_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    decision_id UUID NOT NULL UNIQUE,
    project_id UUID NOT NULL REFERENCES nucleo_lab.projects(id),
    reservation_type TEXT NOT NULL CHECK (reservation_type IN ('PRESUPUESTO','PROYECTO')),
    payload JSONB NOT NULL,
    payload_hash TEXT NOT NULL CHECK (payload_hash ~ '^[a-f0-9]{64}$'),
    estado TEXT NOT NULL CHECK (estado IN ('PENDING','APPROVED','REJECTED','EXPIRED','SUPERSEDED')),
    expires_at TIMESTAMPTZ NOT NULL,
    UNIQUE (approval_id, payload_hash)
)
-- statement
CREATE TABLE nucleo_lab.approval_decisions (
    approval_id UUID PRIMARY KEY,
    payload_hash TEXT NOT NULL,
    actor TEXT NOT NULL,
    decision TEXT NOT NULL CHECK (decision IN ('APPROVED','REJECTED')),
    decided_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    FOREIGN KEY (approval_id, payload_hash)
        REFERENCES nucleo_lab.approval_requests(approval_id, payload_hash)
)
-- statement
CREATE TABLE nucleo_lab.event_outbox (
    event_id UUID PRIMARY KEY,
    source_id UUID NOT NULL UNIQUE,
    body JSONB NOT NULL,
    delivered_at TIMESTAMPTZ
)
-- statement
CREATE TABLE nucleo_lab.event_inbox (
    event_id UUID PRIMARY KEY,
    payload_hash TEXT NOT NULL CHECK (payload_hash ~ '^[a-f0-9]{64}$'),
    applied BOOLEAN NOT NULL
)
-- statement
CREATE TABLE nucleo_lab.decision_log (
    log_seq BIGINT PRIMARY KEY CHECK (log_seq > 0),
    event_text TEXT NOT NULL CHECK (jsonb_typeof(event_text::jsonb) = 'object'),
    payload_hash TEXT NOT NULL CHECK (payload_hash ~ '^[a-f0-9]{64}$'),
    prev_hash TEXT NOT NULL CHECK (prev_hash ~ '^[a-f0-9]{64}$'),
    entry_hash TEXT NOT NULL UNIQUE CHECK (entry_hash ~ '^[a-f0-9]{64}$'),
    creado_en TIMESTAMPTZ NOT NULL,
    UNIQUE (log_seq, entry_hash)
)
-- statement
CREATE FUNCTION nucleo_lab.reject_log_mutation() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION 'decision_log es append-only' USING ERRCODE = '55000';
END;
$$
-- statement
CREATE TRIGGER decision_log_append_only
BEFORE UPDATE OR DELETE OR TRUNCATE ON nucleo_lab.decision_log
FOR EACH STATEMENT EXECUTE FUNCTION nucleo_lab.reject_log_mutation()
-- statement
ALTER TABLE nucleo_lab.decision_log ENABLE ALWAYS TRIGGER decision_log_append_only
-- statement
CREATE TABLE nucleo_lab.objective_coverage (
    task_id UUID NOT NULL REFERENCES nucleo_lab.tasks(task_id),
    criterion_id TEXT NOT NULL,
    required BOOLEAN NOT NULL,
    PRIMARY KEY (task_id, criterion_id)
)
-- statement
CREATE TABLE nucleo_lab.verification_runs (
    run_id UUID PRIMARY KEY,
    task_id UUID NOT NULL REFERENCES nucleo_lab.tasks(task_id),
    state_version INTEGER NOT NULL CHECK (state_version > 0),
    verdict TEXT NOT NULL CHECK (verdict IN ('PASS','FAIL')),
    criteria JSONB NOT NULL CHECK (jsonb_typeof(criteria) = 'object')
)
-- statement
CREATE INDEX verification_runs_state ON nucleo_lab.verification_runs (task_id, state_version)
-- statement
CREATE TABLE nucleo_lab.review_checkpoints (
    log_seq BIGINT NOT NULL,
    entry_hash TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (log_seq, entry_hash),
    FOREIGN KEY (log_seq, entry_hash) REFERENCES nucleo_lab.decision_log(log_seq, entry_hash)
)
-- statement
CREATE TABLE nucleo_lab.audit_anchors (
    log_seq BIGINT NOT NULL,
    entry_hash TEXT NOT NULL,
    sink TEXT NOT NULL CHECK (sink IN ('git','gist')),
    anchored_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    PRIMARY KEY (log_seq, entry_hash, sink),
    FOREIGN KEY (log_seq, entry_hash)
        REFERENCES nucleo_lab.review_checkpoints(log_seq, entry_hash)
)
-- statement
INSERT INTO nucleo_lab.mandates (version) VALUES (1)
-- statement
INSERT INTO nucleo_lab.policy_versions (version) VALUES (1)
-- statement
INSERT INTO nucleo_lab.capability_registry (capability) VALUES ('lab.record')
-- statement
GRANT USAGE ON SCHEMA nucleo_lab TO "core", "policy", "executor", "verifier", "audit"
-- statement
GRANT SELECT ON nucleo_lab.projects, nucleo_lab.mandates, nucleo_lab.policy_versions,
    nucleo_lab.capability_registry, nucleo_lab.verification_runs,
    nucleo_lab.objective_coverage, nucleo_lab.effect_receipts, nucleo_lab.audit_anchors TO "core"
-- statement
GRANT UPDATE (paused) ON nucleo_lab.mandates TO "core"
-- statement
GRANT SELECT, INSERT ON nucleo_lab.tasks, nucleo_lab.artifact_refs, nucleo_lab.actions,
    nucleo_lab.approval_requests, nucleo_lab.event_inbox, nucleo_lab.event_outbox,
    nucleo_lab.decision_log, nucleo_lab.review_checkpoints TO "core"
-- statement
GRANT UPDATE (estado, state_version, reason_code, reason) ON nucleo_lab.tasks TO "core"
-- statement
GRANT SELECT, INSERT, UPDATE ON nucleo_lab.budget_accounts, nucleo_lab.budget_entries TO "core"
-- statement
GRANT SELECT ON nucleo_lab.actions, nucleo_lab.approval_requests TO "policy"
-- statement
GRANT SELECT, INSERT ON nucleo_lab.policy_versions, nucleo_lab.authorizations,
    nucleo_lab.approval_decisions TO "policy"
-- statement
GRANT SELECT ON nucleo_lab.projects, nucleo_lab.mandates, nucleo_lab.policy_versions, nucleo_lab.tasks,
    nucleo_lab.actions, nucleo_lab.authorizations, nucleo_lab.capability_registry TO "executor"
-- statement
GRANT SELECT, INSERT ON nucleo_lab.task_attempts, nucleo_lab.effect_receipts TO "executor"
-- statement
GRANT UPDATE (lease_until) ON nucleo_lab.task_attempts TO "executor"
-- statement
GRANT UPDATE (status, receipt) ON nucleo_lab.effect_receipts TO "executor"
-- statement
GRANT SELECT ON nucleo_lab.budget_accounts, nucleo_lab.budget_entries TO "executor"
-- statement
GRANT UPDATE (exposicion, retenciones, confirmado) ON nucleo_lab.budget_accounts TO "executor"
-- statement
GRANT UPDATE (status, actual) ON nucleo_lab.budget_entries TO "executor"
-- statement
GRANT SELECT ON nucleo_lab.tasks, nucleo_lab.objective_coverage,
    nucleo_lab.effect_receipts TO "verifier"
-- statement
GRANT SELECT, INSERT ON nucleo_lab.verification_runs TO "verifier"
-- statement
GRANT SELECT ON nucleo_lab.decision_log, nucleo_lab.review_checkpoints,
    nucleo_lab.audit_anchors TO "audit"
-- statement
GRANT INSERT ON nucleo_lab.audit_anchors TO "audit"
````

---

## ANEXO: migrations/versions/0003_approval_resume.sql
Commit: 3f7308c575cad08fdf01e5fbaf095960c79a9259; blob: f55c70205772710bbfa2a9e4e7a5400300f0d3ab.

````
ALTER TABLE nucleo_lab.approval_requests
    DROP CONSTRAINT approval_requests_estado_check,
    ADD CONSTRAINT approval_requests_estado_check CHECK
        (estado IN ('PENDING','APPROVED','REJECTED','EXPIRED','SUPERSEDED','CONSUMED')),
    ADD COLUMN created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
    ADD COLUMN consumed_at timestamptz
-- statement
UPDATE nucleo_lab.approval_requests r SET created_at=COALESCE(
    (SELECT (o.body->>'occurred_at')::timestamptz FROM nucleo_lab.event_outbox o
     WHERE o.body->>'aggregate_id'=r.approval_id::text
       AND o.body->>'event_type'='approval.requested' LIMIT 1), r.created_at)
-- statement
CREATE TABLE nucleo_lab.approval_originals (
    approval_id uuid PRIMARY KEY REFERENCES nucleo_lab.approval_requests(approval_id),
    payload jsonb NOT NULL, payload_hash text NOT NULL
)
-- statement
INSERT INTO nucleo_lab.approval_originals SELECT approval_id,payload,payload_hash
    FROM nucleo_lab.approval_requests
-- statement
CREATE FUNCTION nucleo_lab.snapshot_approval() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,nucleo_lab AS $$
BEGIN
    INSERT INTO nucleo_lab.approval_originals VALUES (NEW.approval_id,NEW.payload,NEW.payload_hash);
    RETURN NEW;
END;
$$
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.snapshot_approval() FROM PUBLIC
-- statement
CREATE TRIGGER snapshot_approval AFTER INSERT ON nucleo_lab.approval_requests
    FOR EACH ROW EXECUTE FUNCTION nucleo_lab.snapshot_approval()
-- statement
GRANT SELECT ON nucleo_lab.approval_originals,nucleo_lab.approval_decisions TO "core"
-- statement
CREATE FUNCTION nucleo_lab.serialize_mandate() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    PERFORM pg_advisory_xact_lock(80211::bigint);
    RETURN NEW;
END;
$$
-- statement
CREATE TRIGGER mandate_serialization BEFORE INSERT ON nucleo_lab.mandates
    FOR EACH ROW EXECUTE FUNCTION nucleo_lab.serialize_mandate()
-- statement
CREATE TABLE nucleo_lab.human_clock (
    singleton boolean PRIMARY KEY CHECK(singleton),
    last_seen timestamptz NOT NULL
)
-- statement
INSERT INTO nucleo_lab.human_clock VALUES (TRUE,clock_timestamp())
-- statement
GRANT SELECT ON nucleo_lab.human_clock TO "core","policy"
-- statement
CREATE FUNCTION nucleo_lab.lock_human_clock() RETURNS void
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,nucleo_lab AS $$
BEGIN
    PERFORM 1 FROM nucleo_lab.human_clock WHERE singleton FOR UPDATE;
END;
$$
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.lock_human_clock() FROM PUBLIC
-- statement
GRANT EXECUTE ON FUNCTION nucleo_lab.lock_human_clock() TO "core","policy"
-- statement
CREATE FUNCTION nucleo_lab.human_absent() RETURNS boolean
LANGUAGE sql SET search_path=pg_catalog,nucleo_lab AS $$
    SELECT clock_timestamp()>last_seen+interval '24 hours' FROM nucleo_lab.human_clock
$$
-- statement
CREATE FUNCTION nucleo_lab.approval_clock(p_created timestamptz) RETURNS timestamptz
LANGUAGE sql SET search_path=pg_catalog,nucleo_lab AS $$
    SELECT least(clock_timestamp(),greatest(p_created,last_seen+interval '24 hours'))
    FROM nucleo_lab.human_clock
$$
-- statement
CREATE FUNCTION nucleo_lab.record_human_activity(p_at timestamptz) RETURNS boolean
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,nucleo_lab AS $$
DECLARE prior timestamptz; moment timestamptz; cutoff timestamptz;
BEGIN
    SELECT last_seen INTO prior FROM nucleo_lab.human_clock WHERE singleton FOR UPDATE;
    moment := clock_timestamp();
    IF p_at IS NULL OR p_at>moment OR p_at<moment-interval '5 minutes' OR p_at<=prior THEN
        RETURN FALSE;
    END IF;
    cutoff := prior+interval '24 hours';
    IF moment>cutoff THEN
        UPDATE nucleo_lab.approval_requests
        SET expires_at=expires_at+greatest(interval '0',p_at-greatest(cutoff,created_at))
        WHERE estado IN ('PENDING','APPROVED')
          AND expires_at>greatest(cutoff,created_at);
    END IF;
    UPDATE nucleo_lab.human_clock SET last_seen=p_at WHERE singleton;
    RETURN TRUE;
END;
$$
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.record_human_activity(timestamptz) FROM PUBLIC
-- statement
GRANT EXECUTE ON FUNCTION nucleo_lab.record_human_activity(timestamptz) TO "policy"
-- statement
ALTER TABLE nucleo_lab.actions
    ADD COLUMN estado text NOT NULL DEFAULT 'PROPOSED' CHECK(estado IN ('PROPOSED','AUTHORIZED')),
    ADD COLUMN approval_id uuid UNIQUE REFERENCES nucleo_lab.approval_requests(approval_id),
    ADD COLUMN payload jsonb,
    ADD CONSTRAINT resume_action_body CHECK(approval_id IS NULL OR payload IS NOT NULL)
-- statement
CREATE TABLE nucleo_lab.resume_notices (
    approval_id uuid PRIMARY KEY REFERENCES nucleo_lab.approval_requests(approval_id),
    body text NOT NULL, sent_at timestamptz
)
-- statement
GRANT SELECT,INSERT ON nucleo_lab.resume_notices TO "core"
-- statement
GRANT SELECT,UPDATE(sent_at) ON nucleo_lab.resume_notices TO "policy"
-- statement
CREATE FUNCTION nucleo_lab.lock_resume(p_id uuid)
RETURNS SETOF nucleo_lab.approval_requests
LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,nucleo_lab AS $$
    SELECT * FROM nucleo_lab.approval_requests WHERE approval_id=p_id FOR UPDATE
$$
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.lock_resume(uuid) FROM PUBLIC
-- statement
GRANT EXECUTE ON FUNCTION nucleo_lab.lock_resume(uuid) TO "core"
-- statement
CREATE FUNCTION nucleo_lab.guard_resume_authorization() RETURNS trigger
LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,nucleo_lab AS $$
BEGIN
    IF EXISTS (SELECT FROM nucleo_lab.actions a
        JOIN nucleo_lab.approval_requests r ON r.approval_id=a.approval_id
        WHERE a.action_id=NEW.action_id AND (a.estado<>'AUTHORIZED' OR r.estado<>'CONSUMED'))
    THEN RAISE EXCEPTION 'La aprobación aún no fue consumida' USING ERRCODE='42501';
    END IF;
    RETURN NEW;
END;
$$
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.guard_resume_authorization() FROM PUBLIC
-- statement
CREATE TRIGGER guard_resume_authorization BEFORE INSERT ON nucleo_lab.authorizations
    FOR EACH ROW EXECUTE FUNCTION nucleo_lab.guard_resume_authorization()
-- statement
CREATE FUNCTION nucleo_lab.finish_resume(p_id uuid,p_action uuid,p_request text,p_action_text text)
RETURNS void LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog,nucleo_lab AS $$
DECLARE r nucleo_lab.approval_requests%ROWTYPE; a nucleo_lab.actions%ROWTYPE;
BEGIN
    PERFORM pg_advisory_xact_lock_shared(80211::bigint);
    PERFORM pg_advisory_xact_lock_shared(80212::bigint);
    PERFORM nucleo_lab.lock_human_clock();
    SELECT * INTO r FROM nucleo_lab.approval_requests WHERE approval_id=p_id FOR UPDATE;
    IF NOT FOUND OR r.estado<>'APPROVED' OR nucleo_lab.human_absent()
        OR r.expires_at<=nucleo_lab.approval_clock(r.created_at)
        OR (SELECT COALESCE(bool_or(paused),TRUE) FROM nucleo_lab.mandates)
        OR r.payload IS DISTINCT FROM p_request::jsonb
        OR r.payload_hash IS DISTINCT FROM encode(sha256(convert_to(p_request,'UTF8')),'hex')
        OR NOT EXISTS (SELECT FROM nucleo_lab.approval_originals o
            WHERE o.approval_id=p_id AND o.payload=r.payload AND o.payload_hash=r.payload_hash)
        OR NOT EXISTS (SELECT FROM nucleo_lab.approval_decisions d
            WHERE d.approval_id=p_id AND d.decision='APPROVED' AND d.payload_hash=r.payload_hash)
    THEN RAISE EXCEPTION 'Aprobación no vigente' USING ERRCODE='42501'; END IF;
    SELECT * INTO a FROM nucleo_lab.actions WHERE action_id=p_action;
    IF NOT FOUND OR a.approval_id IS DISTINCT FROM p_id OR a.task_id<>r.decision_id
        OR a.capability<>'lab.record' OR a.estado<>'PROPOSED'
        OR NOT EXISTS (SELECT FROM nucleo_lab.capability_registry
                       WHERE capability=a.capability AND enabled)
        OR r.payload#>>'{event,payload,resume_action,capability}' IS DISTINCT FROM a.capability
        OR r.payload#>'{event,payload,resume_action,payload}' IS DISTINCT FROM a.payload
        OR a.payload IS DISTINCT FROM p_action_text::jsonb
        OR a.payload_hash IS DISTINCT FROM encode(sha256(convert_to(p_action_text,'UTF8')),'hex')
        OR r.payload#>>'{event,payload,cost_ceiling,currency}' IS DISTINCT FROM 'MXN'
        OR r.payload#>>'{event,payload,cost_ceiling,minor_units}' IS DISTINCT FROM a.cost_ceiling::text
        OR NOT EXISTS (SELECT FROM nucleo_lab.tasks t WHERE t.task_id=a.task_id
            AND t.project_id=r.project_id AND t.estado='READY' AND t.payload_hash=r.payload_hash
            AND t.mandate_version=(SELECT max(version) FROM nucleo_lab.mandates)
            AND t.policy_version=(SELECT max(version) FROM nucleo_lab.policy_versions)
            AND t.mandate_version::text=r.payload#>>'{event,mandate_version}'
            AND t.policy_version::text=r.payload#>>'{event,policy_version}')
        OR (a.cost_ceiling>0 AND NOT EXISTS (SELECT FROM nucleo_lab.budget_entries b
            WHERE b.action_id=a.action_id AND b.task_id=a.task_id AND b.project_id=r.project_id
              AND b.amount=a.cost_ceiling AND b.status='HELD'))
    THEN RAISE EXCEPTION 'Acción no vinculada o sin reserva' USING ERRCODE='42501'; END IF;
    UPDATE nucleo_lab.approval_requests SET estado='CONSUMED',consumed_at=clock_timestamp()
        WHERE approval_id=p_id;
    UPDATE nucleo_lab.actions SET estado='AUTHORIZED' WHERE action_id=p_action;
    INSERT INTO nucleo_lab.authorizations(action_id,policy_version,payload_hash)
        VALUES(p_action,(r.payload#>>'{event,policy_version}')::integer,a.payload_hash);
END;
$$
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.finish_resume(uuid,uuid,text,text) FROM PUBLIC
-- statement
GRANT EXECUTE ON FUNCTION nucleo_lab.finish_resume(uuid,uuid,text,text) TO "core"
-- statement
CREATE FUNCTION nucleo_lab.invalidate_resume(p_id uuid) RETURNS void
LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog,nucleo_lab AS $$
    UPDATE nucleo_lab.approval_requests SET estado='SUPERSEDED'
        WHERE approval_id=p_id AND estado='APPROVED'
$$
-- statement
REVOKE ALL ON FUNCTION nucleo_lab.invalidate_resume(uuid) FROM PUBLIC
-- statement
GRANT EXECUTE ON FUNCTION nucleo_lab.invalidate_resume(uuid) TO "core"
-- statement
CREATE OR REPLACE FUNCTION nucleo_lab.resolve_approval(
    p_id uuid, p_hash text, p_payload text, p_decision text, p_actor text
) RETURNS text
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, nucleo_lab AS $$
DECLARE
    r nucleo_lab.approval_requests%ROWTYPE;
    prior nucleo_lab.approval_decisions%ROWTYPE;
    target text;
    moment timestamptz;
    log_at timestamptz;
    seq bigint;
    prev text;
    event_text text;
    event_hash text;
    entry_hash text;
BEGIN
    IF p_decision IS NULL OR p_decision NOT IN ('APPROVED','REJECTED','EXPIRED')
       OR p_actor IS NULL OR length(p_actor) NOT BETWEEN 1 AND 128 THEN
        RETURN 'CONFLICT';
    END IF;
    IF p_decision = 'EXPIRED' AND p_actor <> 'system:expiry' THEN
        RETURN 'CONFLICT';
    END IF;
    PERFORM pg_advisory_xact_lock_shared(80211::bigint);
    PERFORM pg_advisory_xact_lock_shared(80212::bigint);
    PERFORM nucleo_lab.lock_human_clock();
    SELECT * INTO r FROM nucleo_lab.approval_requests
        WHERE approval_id=p_id FOR UPDATE;
    IF NOT FOUND THEN RETURN 'NOT_FOUND'; END IF;
    -- Compare both the exact hashed bytes and the semantic stored JSON.
    IF p_hash IS DISTINCT FROM r.payload_hash
       OR encode(sha256(convert_to(p_payload,'UTF8')),'hex') IS DISTINCT FROM r.payload_hash
       OR p_payload::jsonb IS DISTINCT FROM r.payload THEN
        RETURN 'CONFLICT';
    END IF;
    IF r.estado <> 'PENDING' THEN
        IF r.estado IN ('APPROVED','REJECTED') THEN
            SELECT * INTO prior FROM nucleo_lab.approval_decisions WHERE approval_id=p_id;
            IF NOT FOUND OR prior.decision <> p_decision OR prior.actor <> p_actor
               OR prior.payload_hash <> p_hash THEN RETURN 'CONFLICT'; END IF;
        END IF;
        RETURN r.estado;
    END IF;
    moment := clock_timestamp();
    IF r.expires_at <= nucleo_lab.approval_clock(r.created_at) THEN
        target := 'EXPIRED';
    ELSIF p_decision = 'EXPIRED' THEN
        RETURN 'PENDING';
    ELSE
        IF nucleo_lab.human_absent() THEN RETURN 'ABSENT'; END IF;
        target := p_decision;
    END IF;
    IF target = 'APPROVED' THEN
        IF NOT EXISTS (SELECT FROM nucleo_lab.approval_originals o
            WHERE o.approval_id=r.approval_id AND o.payload_hash=r.payload_hash
              AND o.payload=r.payload) THEN RETURN 'STALE'; END IF;
        IF (SELECT COALESCE(bool_or(paused),TRUE) FROM nucleo_lab.mandates) THEN
            RETURN 'PAUSED';
        END IF;
        IF (r.payload #>> '{event,policy_version}') IS DISTINCT FROM
              (SELECT max(version)::text FROM nucleo_lab.policy_versions)
           OR (r.payload #>> '{event,mandate_version}') IS DISTINCT FROM
              (SELECT max(version)::text FROM nucleo_lab.mandates) THEN
            RETURN 'STALE';
        END IF;
    END IF;
    IF target IN ('APPROVED','REJECTED') THEN
        PERFORM nucleo_lab.record_human_activity(moment);
        INSERT INTO nucleo_lab.approval_decisions
            (approval_id,payload_hash,actor,decision,decided_at)
            VALUES (p_id,p_hash,p_actor,target,moment);
        INSERT INTO nucleo_lab.event_outbox (event_id,source_id,body)
        SELECT e, p_id, (r.payload->'event') || jsonb_build_object(
            'event_id',e,'event_type','approval.decided','occurred_at',moment,
            'producer_id','nucleo.policy','producer_role','policy',
            'causation_id',r.payload#>>'{event,event_id}',
            'aggregate_type','approval','aggregate_id',p_id,'aggregate_version',2,
            'task_id',NULL,'payload',jsonb_build_object('approval_id',p_id,
                'decision_id',r.decision_id,'decision',target,'payload_hash',p_hash))
        FROM (SELECT gen_random_uuid() AS e) AS new_event;
    ELSE
        p_actor := 'system:expiry';
    END IF;
    UPDATE nucleo_lab.approval_requests SET estado=target,resolved_at=moment
        WHERE approval_id=p_id;
    -- Same transaction and advisory lock as the existing append-only hash chain.
    PERFORM pg_advisory_xact_lock(80213::bigint);
    SELECT d.log_seq,d.entry_hash INTO seq,prev
        FROM nucleo_lab.decision_log d ORDER BY d.log_seq DESC LIMIT 1;
    seq := COALESCE(seq,0)+1;
    prev := COALESCE(prev,repeat('0',64));
    log_at := clock_timestamp();
    event_text := format(
        '{"actor":%s,"approval_id":%s,"payload_hash":%s,"state":%s,"type":"approval.resolved"}',
        to_json(p_actor),to_json(p_id::text),to_json(p_hash),to_json(target));
    event_hash := encode(sha256(convert_to(event_text,'UTF8')),'hex');
    entry_hash := encode(sha256(convert_to(format(
        '{"at":"%s","payload_hash":"%s","prev_hash":"%s","seq":%s}',
        to_char(log_at AT TIME ZONE 'UTC','YYYY-MM-DD"T"HH24:MI:SS.US"+00:00"'),
        event_hash,prev,seq),'UTF8')),'hex');
    INSERT INTO nucleo_lab.decision_log
        (log_seq,event_text,payload_hash,prev_hash,entry_hash,creado_en)
        VALUES (seq,event_text,event_hash,prev,entry_hash,log_at);
    RETURN target;
END;
$$
````

---

## ANEXO: tests/integration/test_approval_resume.py
Commit: 3f7308c575cad08fdf01e5fbaf095960c79a9259; blob: 5a0c4b67e96cd3efcd555785ab983b159d964a2f.

````
import asyncio
from copy import deepcopy
from datetime import UTC, datetime
from uuid import UUID

import asyncpg
import pytest

from adapters.postgres_approval import ApprovalQueue
from adapters.postgres_execution import Dispatcher
from adapters.postgres_log import PostgresDecisionLog
from adapters.postgres_resume import PostgresResume
from core.approval import ApprovalState
from core.data import Document, canonical, sha256
from core.fsm import State, StateSnapshot
from core.reservas import ReservaTipo
from tests.acceptance.test_critical import BalaDouble
from tests.conftest import Lab
from tests.fixtures import create_request


def resumer(lab: Lab) -> PostgresResume:
    return PostgresResume(lab.store, lab.budget, lab.permissions)


async def approved(lab: Lab, cents: int = 100) -> tuple[UUID, UUID, Document]:
    request = create_request(lab.project, cents)
    request["event"]["payload"]["resume_action"] = {
        "capability": "lab.record", "payload": {"message": "prueba de reanudación"},
    }
    lab.bus.validate(request["event"])
    sub = await lab.store.submit(request, ReservaTipo.PRESUPUESTO)
    queue = ApprovalQueue(lab.pools["policy"])
    assert await queue.decide(
        sub.id, sha256(canonical(request)), ApprovalState.APPROVED, "human:test"
    ) is ApprovalState.APPROVED
    return sub.id, sub.task_id, request


async def test_r01_flujo_feliz(lab: Lab) -> None:
    approval, task, _ = await approved(lab)
    assert await resumer(lab).resume(approval) == "READY"
    assert await lab.store.get(task) == StateSnapshot(State.READY, 2)
    owner = lab.pools["postgres"]
    assert await owner.fetchval(
        "SELECT estado FROM nucleo_lab.approval_requests WHERE approval_id=$1", approval
    ) == "CONSUMED"
    assert await owner.fetchval(
        """SELECT count(*) FROM nucleo_lab.actions a JOIN nucleo_lab.authorizations z
           USING(action_id) WHERE a.approval_id=$1 AND a.estado='AUTHORIZED'""", approval
    ) == 1
    assert (await lab.budget.snapshot(lab.project, task)).held == 100
    assert await owner.fetchval("SELECT count(*) FROM nucleo_lab.effect_receipts") == 0
    assert await owner.fetchval(
        """SELECT count(*) FROM nucleo_lab.event_outbox
           WHERE body->>'event_type'='approval.decided'"""
    ) == 1
    assert await PostgresDecisionLog(lab.pools["core"]).verificar_cadena()


@pytest.mark.parametrize("changed", ["payload", "policy", "mandate", "stored"])
async def test_r02_alteracion(lab: Lab, changed: str) -> None:
    approval, task, request = await approved(lab)
    candidate = deepcopy(request)
    if changed == "payload":
        candidate["event"]["payload"]["resume_action"]["payload"]["message"] = "otro"
    elif changed == "policy":
        await lab.pools["policy"].execute("INSERT INTO nucleo_lab.policy_versions(version) VALUES(2)")
    elif changed == "mandate":
        await lab.pools["postgres"].execute("INSERT INTO nucleo_lab.mandates(version) VALUES(2)")
    else:
        await lab.pools["postgres"].execute(
            """UPDATE nucleo_lab.approval_requests
               SET payload=jsonb_set(payload,'{event,payload,resume_action,payload,message}',
               '"otro"'::jsonb) WHERE approval_id=$1""", approval,
        )
    assert await resumer(lab).resume(approval, candidate) == "CORRECTING"
    assert (await lab.store.get(task)) == StateSnapshot(State.CORRECTING, 2)
    assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.actions") == 0
    assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.budget_entries") == 0


async def test_r03_presupuesto_agotado(lab: Lab) -> None:
    approval, task, _ = await approved(lab)
    await lab.pools["postgres"].execute(
        "UPDATE nucleo_lab.projects SET autonomous_budget_mxn=0 WHERE id=$1", lab.project
    )
    assert await resumer(lab).resume(approval) == "BLOCKED"
    owner = lab.pools["postgres"]
    assert await owner.fetchval(
        "SELECT reason_code FROM nucleo_lab.tasks WHERE task_id=$1", task
    ) == "INSUFFICIENT_BUDGET"
    assert await owner.fetchval("SELECT count(*) FROM nucleo_lab.actions") == 0
    assert await owner.fetchval("SELECT count(*) FROM nucleo_lab.budget_entries") == 0
    assert "INSUFFICIENT_BUDGET" in (await ApprovalQueue(lab.pools["policy"]).notices())[0][1]


@pytest.mark.parametrize("before_commit", [True, False])
async def test_r04_idempotencia_reinicio(lab: Lab, before_commit: bool) -> None:
    approval, task, _ = await approved(lab)
    if before_commit:
        await lab.inject("authorizations")
        with pytest.raises(asyncpg.RaiseError, match="fallo de prueba"):
            await resumer(lab).resume(approval)
        await lab.recover("authorizations")
        assert await lab.store.get(task) is None
        assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.actions") == 0
        assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.budget_entries") == 0
    else:
        assert await resumer(lab).resume(approval) == "READY"
    await lab.reconnect()
    results = await asyncio.gather(*(resumer(lab).resume(approval) for _ in range(5)))
    assert results.count("READY") == int(before_commit)
    assert results.count("CONSUMED") == 5-int(before_commit)
    owner = lab.pools["postgres"]
    assert await owner.fetchval("SELECT count(*) FROM nucleo_lab.actions") == 1
    assert await owner.fetchval("SELECT count(*) FROM nucleo_lab.budget_entries") == 1
    assert await owner.fetchval("SELECT count(*) FROM nucleo_lab.authorizations") == 1
    assert await owner.fetchval("SELECT count(*) FROM nucleo_lab.effect_receipts") == 0


async def test_absencia_congela_sin_revocar_expirados(lab: Lab) -> None:
    approval, _, _ = await approved(lab)
    owner = lab.pools["postgres"]
    await owner.execute(
        "UPDATE nucleo_lab.human_clock SET last_seen=clock_timestamp()-interval '30 hours'"
    )
    await owner.execute(
        """UPDATE nucleo_lab.approval_requests
           SET created_at=clock_timestamp()-interval '10 hours',
               expires_at=clock_timestamp()-interval '1 hour' WHERE approval_id=$1""", approval
    )
    assert await resumer(lab).resume(approval) == "ABSENT"
    queue = ApprovalQueue(lab.pools["policy"])
    assert await queue.note_activity(datetime.now(UTC))
    assert await owner.fetchval(
        "SELECT expires_at>clock_timestamp() FROM nucleo_lab.approval_requests WHERE approval_id=$1",
        approval,
    )
    assert await resumer(lab).resume(approval) == "READY"


async def test_legacy_no_autoriza_accion_inventada(lab: Lab) -> None:
    request = create_request(lab.project, 5001)
    sub = await lab.store.submit(request, ReservaTipo.PRESUPUESTO)
    await ApprovalQueue(lab.pools["policy"]).decide(
        sub.id, sha256(canonical(request)), ApprovalState.APPROVED, "human:test"
    )
    assert await resumer(lab).resume(sub.id) == "CORRECTING"
    assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.actions") == 0

async def test_r04_reinicio_despacho_con_recibo_perdido(lab: Lab) -> None:
    approval, task, request = await approved(lab)
    assert await resumer(lab).resume(approval) == "READY"
    action_id = await lab.pools["core"].fetchval(
        "SELECT action_id FROM nucleo_lab.actions WHERE approval_id=$1", approval
    )
    payload = request["event"]["payload"]["resume_action"]["payload"]
    for target in (State.ASSIGNED, State.RUNNING):
        snapshot = await lab.store.get(task)
        assert snapshot is not None
        assert await lab.store.transition(task, snapshot, target, "LAB", "Simulación")
    lease = await lab.lease(task)
    bala = BalaDouble(lose_response=True, actual=80)
    assert await Dispatcher(lab.execution, bala).dispatch(lease, action_id, payload) is None
    assert bala.sends == 1
    assert await lab.store.block_unknown(task)
    await lab.expire(lease)
    await lab.reconnect()
    assert await resumer(lab).resume(approval) == "CONSUMED"
    new_lease = await lab.lease(task, "reconciler", reconcile=True)
    worker = Dispatcher(lab.execution, bala)
    assert await worker.dispatch(new_lease, action_id, payload) is None
    receipt = await worker.reconcile(new_lease, action_id, payload)
    assert receipt is not None and receipt["status"] == "CONFIRMED"
    assert (bala.sends, bala.reads) == (1, 1)
    balance = await lab.budget.snapshot(lab.project, task)
    assert (balance.held, balance.exposure, balance.confirmed) == (0, 0, 80)
````

---

## ANEXO: config/permissions.yaml
Commit: 3f7308c575cad08fdf01e5fbaf095960c79a9259; blob: 7a405c9cee43f30cbe7fe219b7c5912505c210f4.

````
# Configuración de laboratorio. TODO(v0.5): cargar el catálogo autorizado.
version: 1
actions:
  lab.record: [executor]
  bus.task.state_changed: [core]
  bus.approval.decided: [policy, human_gateway]
````

---

## ANEXO: config/lab.py
Commit: 3f7308c575cad08fdf01e5fbaf095960c79a9259; blob: 1f4660d720ff5725268432fb9316ba18ddbdaea4.

````
from types import MappingProxyType

from core.fsm import State, TransitionTable

# Estas aristas permiten ejecutar los casos de laboratorio. La matriz v0.5
# completa debe sustituir esta configuración antes de habilitar producción.
LAB_TRANSITIONS: TransitionTable = MappingProxyType(
    {
        State.CREATED: frozenset({State.READY}),
        State.READY: frozenset({State.ASSIGNED}),
        State.ASSIGNED: frozenset({State.RUNNING}),
        State.RUNNING: frozenset({State.RECONCILING, State.VERIFYING, State.WAITING_APPROVAL}),
        State.WAITING_APPROVAL: frozenset({State.READY, State.CORRECTING, State.BLOCKED}),
        State.RECONCILING: frozenset({State.BLOCKED}),
        State.VERIFYING: frozenset({State.ACCEPTED}),
    }
)
````

---

## ANEXO: adapters/postgres_common.py
Commit: 3f7308c575cad08fdf01e5fbaf095960c79a9259; blob: 17caf8dfb35cbca211a775bdf8dd30172bd26177.

````
from uuid import UUID

from asyncpg import Connection

PAUSE_LOCK = 80211
POLICY_LOCK = 80212
LOG_LOCK = 80213
TASK_LOCK = 80301
EVENT_LOCK = 80302
BUDGET_PROJECT_LOCK = 80303
BUDGET_ACTION_LOCK = 80304


async def lock(conn: Connection, namespace: int, key: UUID) -> None:
    await conn.execute(
        "SELECT pg_advisory_xact_lock($1::integer, hashtext($2))", namespace, str(key)
    )


async def shared(conn: Connection, key: int) -> None:
    await conn.execute("SELECT pg_advisory_xact_lock_shared($1::bigint)", key)


async def exclusive(conn: Connection, key: int) -> None:
    await conn.execute("SELECT pg_advisory_xact_lock($1::bigint)", key)


async def paused(conn: Connection) -> bool:
    return (
        await conn.fetchval("SELECT COALESCE(bool_or(paused), TRUE) FROM nucleo_lab.mandates")
        is True
    )


async def policy_version(conn: Connection) -> int:
    version = await conn.fetchval("SELECT max(version) FROM nucleo_lab.policy_versions")
    if type(version) is not int:
        raise RuntimeError("No existe política activa")
    return version
````

---

## ANEXO: core/budget.py
Commit: 3f7308c575cad08fdf01e5fbaf095960c79a9259; blob: 5fe233a1f0c53675e86b1a21322d9615792d142b.

````
from dataclasses import dataclass

MXN = "MXN"
MONTH_LIMIT = 30_000
TASK_LIMIT = 5_000
EXPOSURE_LIMIT = 10_000


def money(value: int) -> int:
    if type(value) is not int or value < 0:
        raise ValueError("El monto debe ser un entero no negativo en centavos de MXN")
    return value


@dataclass(frozen=True)
class Budget:
    authorized: int
    confirmed: int
    exposure: int
    held: int
    task_limit: int = TASK_LIMIT
    task_committed: int = 0
    project_exposure: int = 0

    @property
    def available(self) -> int:
        return self.authorized - self.confirmed - self.exposure - self.held

    def allows(self, cents: int) -> bool:
        return (
            cents <= self.available
            and cents <= self.task_limit - self.task_committed
            and cents <= EXPOSURE_LIMIT - max(self.exposure, self.project_exposure)
        )


class BudgetUnavailable(ValueError):
    pass


class InsufficientBudget(ValueError):
    pass
````

---

## ANEXO: adapters/postgres_log.py
Commit: 3f7308c575cad08fdf01e5fbaf095960c79a9259; blob: 65dc7ed67cec040001eeba4968c8c29e0eb4199d.

````
from datetime import UTC, datetime

from asyncpg import Connection, Pool

from adapters.postgres_common import LOG_LOCK, exclusive
from core.data import Document, canonical, sha256
from interfaces.ports import Head

GENESIS = Head(0, "0" * 64)


def entry_hash(seq: int, prev: str, payload_hash: str, at: datetime) -> str:
    return sha256(
        canonical(
            {
                "seq": seq,
                "prev_hash": prev,
                "payload_hash": payload_hash,
                "at": at.astimezone(UTC).isoformat(timespec="microseconds"),
            }
        )
    )


async def append_in(conn: Connection, evento: Document) -> str:
    text = canonical(evento)
    payload_hash = sha256(text)
    await exclusive(conn, LOG_LOCK)
    head = await conn.fetchrow(
        "SELECT log_seq,entry_hash FROM nucleo_lab.decision_log ORDER BY log_seq DESC LIMIT 1"
    )
    seq, prev = (
        (GENESIS.seq + 1, GENESIS.hash)
        if head is None
        else (head["log_seq"] + 1, head["entry_hash"])
    )
    now = datetime.now(UTC)
    digest = entry_hash(seq, prev, payload_hash, now)
    await conn.execute(
        """INSERT INTO nucleo_lab.decision_log
           (log_seq,event_text,payload_hash,prev_hash,entry_hash,creado_en)
           VALUES ($1,$2,$3,$4,$5,$6)""",
        seq,
        text,
        payload_hash,
        prev,
        digest,
        now,
    )
    return digest


class PostgresDecisionLog:
    def __init__(self, pool: Pool) -> None:
        self.pool = pool

    async def registrar(self, evento: Document) -> str:
        async with self.pool.acquire() as conn, conn.transaction():
            return await append_in(conn, evento)

    async def head(self) -> Head:
        row = await self.pool.fetchrow(
            "SELECT log_seq,entry_hash FROM nucleo_lab.decision_log ORDER BY log_seq DESC LIMIT 1"
        )
        return GENESIS if row is None else Head(row["log_seq"], row["entry_hash"])

    async def verificar_cadena(self, checkpoint: Head | None = None) -> bool:
        head = GENESIS
        found = checkpoint is None or checkpoint == GENESIS
        async with self.pool.acquire() as conn, conn.transaction(readonly=True):
            async for row in conn.cursor("SELECT * FROM nucleo_lab.decision_log ORDER BY log_seq"):
                seq = head.seq + 1
                payload_hash = sha256(row["event_text"])
                digest = entry_hash(seq, head.hash, payload_hash, row["creado_en"])
                if (seq, head.hash, payload_hash, digest) != (
                    row["log_seq"],
                    row["prev_hash"],
                    row["payload_hash"],
                    row["entry_hash"],
                ):
                    return False
                head = Head(seq, digest)
                found = found or head == checkpoint
        return found
````

---

## ANEXO: docs/SEMANA-3-REANUDACION.md
Commit: 3696130d6f091de78b950bfdd020200f3ff14c67; blob: 42d0cbda9e010b13ccfbdcab81a49269da690482.

````
# Semana 3 — reanudación post-aprobación (laboratorio)
Encargo de Alan del 2026-12-02. Implementación y aceptación automatizada COMPLETADAS EN LABORATORIO. CI exitoso; auditoría independiente y prueba del nuevo flujo en Bala Server pendientes.

- El intake histórico guarda solicitudes sin crear tarea. El trabajador de reanudación materializa WAITING_APPROVAL únicamente a partir del original conservado y su decisión. Si la aprobación no contiene una acción explícita, no inventa una. La extensión de laboratorio `event.payload.resume_action` admite exclusivamente `lab.record` con payload exacto y costo de la solicitud. Las aprobaciones anteriores sin esta extensión se invalidan hacia CORRECTING; no desplegar el trabajador sobre colas existentes sin revisar.
- Verifica hash canónico del original, decisión, copia actual, candidato cuando existe, identidad y versiones activas; las discrepancias van a CORRECTING. Si la evidencia original no es fiable, se invalida sin construir una tarea a partir de datos corruptos.
- Reserva mediante PostgresBudget.reservar en la misma conexión/transacción. No cambia topes de $50 por tarea, $300 mensuales ni $100 exposición. Aprobación humana no amplía presupuesto. Insuficiencia: BLOCKED/INSUFFICIENT_BUDGET, aviso durable; la aprobación no se reutiliza.
- Bloqueo SELECT FOR UPDATE y consumo CONSUMED atómico con READY, retención, acción AUTHORIZED, autorización y log. No llamada a Bala. UUID determinista, rollback completo e idempotencia. La identidad policy no puede autorizar una acción ligada a aprobación no consumida.
- approval.decided se publica en outbox al resolver decisión nueva. El trabajador consulta la cola durable; no presupone transporte externo.
- Ausencia: nueva instrucción explícita de Alan congela el reloj de aprobación tras 24 h sin presencia. No congela deadline de tarea. Se reanuda al recibir mensaje Telegram privado autorizado y reciente (ventana 5 min, marca monotónica; /present). Una decisión humana nueva dentro de la ventana activa también actualiza la presencia; un callback repetido no la actualiza. Una aprobación ya vencida antes del inicio de congelación no revive. Mientras ausente no se consumen decisiones. La migración inicializa el reloj con hora de instalación, no acredita presencia histórica. El protocolo anterior de roles.md decía expirar tras 24 h; esta implementación de laboratorio requiere reconciliación normativa del documento por Alan/DeepSeek.
- Los avisos de fallo se almacenan de modo durable y Telegram los envía si está conectado; reintento tras fallo de red, posible duplicado de notificación, no duplicado de acción.
- El trabajador se habilita expresamente con `python -m adapters.postgres_resume --lab-resume [--once]`; no está en Compose ni se despliega automáticamente. Orchestrator admite puerto ApprovalResumer opcional antes del ciclo de percepción. El contrato completo v0.5, la integración efectiva con Bala y el dictamen íntegro de DeepSeek no están acreditados por este cambio.
- Pruebas R01–R04 en tests/integration/test_approval_resume.py, más ausencia y legado. R04 prueba rollback inyectado y pérdida de respuesta postcommit, concurrentes tras reconectar. R04 incluye también una ejecución sintética con pérdida de respuesta de BalaDouble, reinicio y conciliación sin reenvío ni doble cargo. El dispatcher preexistente conserva UNKNOWN y fencing; no se pretende probar un gasto real.

## Evidencia de CI — 02 dic 2026 (hora local)

Commit técnico: [3f7308c](https://github.com/mrrobot404404/Contexto-II-Nucleo/commit/3f7308c575cad08fdf01e5fbaf095960c79a9259). Ejecución [47020460342](https://github.com/mrrobot404404/Contexto-II-Nucleo/actions/runs/47020460342), concluida success. Logs consultados directamente por GPT:

| Comprobación | Resultado |
|---|---|
| Ruff | success |
| mypy estricto | success |
| Migración 0003 y upgrade repetido | success |
| Unitarias | 19/19 |
| Integración | 19/19, incluidas 11 del archivo nuevo |
| Aceptación | 23/23 |
| Total | 61/61 |

Los 11 casos nuevos incluyen R01 (1), R02 (4: candidato, política, mandato y payload almacenado), R03 (1), R04 (3: rollback, postcommit y recibo perdido de BalaDouble), ausencia (1) y legado (1). Se comprobaron las dos primeras ejecuciones fallidas: lint y delimitadores SQL; corregidas antes del CI exitoso. No se ejecutó la migración en Bala Server ni se autorizó una acción real.

## Relevo al director técnico y auditor

DeepSeek: confirmar los supuestos implementados frente al dictamen íntegro y la discrepancia normativa de TTL. Claude: auditar el commit técnico, DDL y funciones SECURITY DEFINER, permisos y concurrencia, presencia, autorización/retención atómica, fencing, recuperación y casos residuales. Se conserva la decisión humana final. No se amplía el mandato. No se repiten pruebas acreditadas salvo justificación.
````
