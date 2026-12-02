# Contexto II — El Núcleo · Semanas 1–2

30 de noviembre de 2026 · Entrega de implementación para revisión

El perfil `lab` implementa la FSM con 11 estados en PostgreSQL, la evaluación
determinista P1–P6, el presupuesto transaccional, la admisión HTTP y el log
append-only. Incluye las 21 tablas de la migración de laboratorio, CI y los ocho
casos críticos. El JSON Schema del bus conserva la versión `1.0.0` y los 13
tipos provistos.

## Entregables

| Entregable | Resultado |
|---|---|
| 1 · Repositorio | Módulos completos, puertos, adaptadores, validadores, configuración, Docker Compose, lock de uv y composition root. |
| 2 · FSM | `StateSnapshot` lleva `state_version`. La función pura devuelve una transición o `None`. `PostgresStore.transition` aplica el CAS y devuelve `bool`. El `CHECK` de `tasks` acepta los 11 estados aprobados. |
| 3 · Reservas | P1–P6 como funciones puras, consulta a `BudgetStore` y pruebas de C1, C2, C3 y aislamiento de imports. |
| 4 · Auditoría | SHA-256 con secuencia, hash del payload, hash anterior y fecha. Trigger para UPDATE, DELETE y TRUNCATE. Anclajes Git y Gist independientes. |
| 5 · Presupuesto | `reservar`, `confirmar` y `liberar` en centavos, con `SELECT ... FOR UPDATE` ordenado por proyecto y periodo. El asiento y los contadores de la cuenta se actualizan en la misma transacción. |
| 6 · HTTP | `POST /tareas` valida el esquema de admisión y el sobre del bus. Ejecuta C1 y devuelve `201` al crear la tarea o `202` al encolar una aprobación. La escritura incluye outbox y auditoría. |
| 7 · Migraciones | Alembic instala las 21 tablas bajo `nucleo_lab`, instala pgvector y aplica los permisos de las cinco identidades. |
| 8 · CI | GitHub Actions ejecuta Ruff, mypy estricto, las tres suites y Alembic con PostgreSQL 16. El ruleset que exige `nucleo-ci` se configura en el repositorio de destino. |
| 9 · Aceptación | T07, T08, T09, T10, T11, T12, T13 y T16 se ejecutaron con PostgreSQL real. T16 incluye los casos antes del commit y después del commit con pérdida de respuesta. |

## Límites verificados y TODOs

- **FSM y DDL v0.5.** El extracto enumera los estados. Quedan pendientes la matriz de
  aristas y el DDL completo. `core/fsm.py` rechaza una arista ausente. El perfil
  `lab` carga explícitamente aristas para los casos probados. El kill switch
  aplica `MANDATE_PAUSED` a las tareas activas y conserva las terminales y los
  motivos de bloqueo existentes. TODO(v0.5) Incorporar la matriz normativa y
  cotejar las claves, columnas e índices del DDL.
- **Admisión y permisos.** El sobre oficial permanece en
  `schemas/event-bus.schema.json`. El DTO HTTP, los permisos de acción y los
  payloads de `task.state_changed` y `approval.requested` son configuraciones de
  laboratorio. La cola lógica usa `approval_requests` y `approval_decisions`,
  con idempotencia por ID y hash y vencimientos a 24 h o 72 h. TODO(v0.5) Derivar
  los hechos de mandato y política en el adaptador final. El ciclo de decisión
  y vencimiento de la cola corresponde a la semana 3.
- **Presupuesto.** Se aplica 300 MXN por proyecto y mes, 50 MXN por tarea y
  100 MXN de exposición pendiente por proyecto. T07 prueba dos retenciones
  concurrentes de 200 MXN en una cuenta de 300 MXN. El despacho con gasto exige
  una retención vinculada a la tarea y respeta su tope. Un recibo por encima de
  lo retenido deja el efecto pendiente de conciliación.
- **Bala y efectos.** El claim conserva `UNKNOWN` antes del primer POST. Tras
  perder una respuesta, las consultas de recibo se reintentan con la misma
  `effect_key` y el POST queda en un envío. Un fallo entre el commit del claim
  y el envío deja exposición retenida hasta que exista evidencia suficiente.
  TODO(Bala) Acordar el transporte, los recibos y la validación de fence y
  política en Bala al aplicar el efecto. El lock de política cubre el commit
  local y existe una ventana posterior hasta que Bala recibe la solicitud.
- **Alcance de la ejecución.** La admisión y las operaciones de administración
  se prueban por HTTP. El bucle C1–C3, los modelos, el transporte de Bala y Gist
  se ejercitan con dobles. El test Git escribe en un repositorio local temporal.
  Quedan pendientes la conexión a Bala, los avisos Redis, la ejecución con
  modelos Ollama y el anclaje en las dos ubicaciones externas. Las pruebas de
  CI se ejecutaron en el entorno local de verificación. El job y la protección
  de rama de GitHub quedan por aplicar en Git.
- **Recuperación.** T16 usa fallos SQL inyectados, pérdida simulada de respuestas
  y conexiones nuevas para intake, inbox con CAS, reserva, confirmación,
  liberación, claim y registro de recibos. El recibo externo vive en el doble
  de Bala durante la reconexión.

## Extracción del repositorio

Guarda este Markdown y ejecuta lo siguiente desde el directorio que contendrá
el repositorio. El comando crea `nucleo/` y requiere que esa ruta esté libre.

~~~sh
python3 - Contexto-II-Nucleo-semanas-1-2.md nucleo <<'PY'
import re
import sys
from pathlib import Path, PurePosixPath

document = Path(sys.argv[1]).read_text(encoding="utf-8")
section = document.split("\n## Código completo\n", 1)[1]
tick = chr(96)
fence = tick * 4
pattern = rf"^### {tick}([^\n{tick}]+){tick}\n\n{fence}[^\n]*\n(.*?)^{fence}$"
blocks = re.findall(pattern, section, flags=re.MULTILINE | re.DOTALL)
files = {}
for name, code in blocks:
    path = PurePosixPath(name)
    if path.is_absolute() or ".." in path.parts or "\\" in name or name in files:
        raise ValueError(f"Ruta de archivo inválida: {name}")
    files[name] = code
required = {"pyproject.toml", "uv.lock", "main.py", "docker-compose.yml", "README.md"}
if not required <= files.keys():
    raise ValueError("Faltan archivos requeridos en el documento")
root = Path(sys.argv[2])
root.mkdir()
for name, code in files.items():
    destination = root / name
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_bytes(code.encode("utf-8"))
print(f"{len(files)} archivos extraídos en {root}")
PY
~~~

## Arranque y pruebas

~~~sh
cd nucleo
python3 -m config.secrets
docker compose up -d --build
docker compose ps -a
export NUCLEO_PROFILE=lab
uv sync --locked --python 3.12
uv run --locked alembic upgrade head
uv run --locked alembic current
uv run --locked ruff check .
uv run --locked mypy --strict .
uv run --locked pytest -q -rA tests/unit
uv run --locked pytest -q -rA tests/integration
uv run --locked pytest -q -rA tests/acceptance
~~~

El `README.md` incluye el alta de un proyecto y dos solicitudes HTTP de
ejemplo. Las pruebas con PostgreSQL crean bases de datos temporales en la
instancia de laboratorio. La API queda enlazada al loopback del host.

## Estructura del repositorio

```text
nucleo/
├── .github/
│   └── workflows/
│       └── ci.yml
├── adapters/
│   ├── __init__.py
│   ├── bala_http.py
│   ├── checkpoints.py
│   ├── llm_router.py
│   ├── postgres_budget.py
│   ├── postgres_common.py
│   ├── postgres_execution.py
│   ├── postgres_log.py
│   └── postgres_store.py
├── api/
│   ├── __init__.py
│   ├── admin.py
│   ├── auth.py
│   └── intake.py
├── config/
│   ├── __init__.py
│   ├── lab.py
│   ├── permissions.yaml
│   ├── policy.py
│   ├── secrets.py
│   └── settings.py
├── core/
│   ├── __init__.py
│   ├── approval.py
│   ├── budget.py
│   ├── data.py
│   ├── fsm.py
│   ├── orchestrator.py
│   ├── permissions.py
│   └── reservas.py
├── interfaces/
│   ├── __init__.py
│   └── ports.py
├── migrations/
│   ├── versions/
│   │   ├── 0001_nucleo_lab.py
│   │   └── 0001_nucleo_lab.sql
│   ├── __init__.py
│   ├── bootstrap_roles.py
│   ├── env.py
│   └── script.py.mako
├── schemas/
│   ├── event-bus.schema.json
│   └── intake.lab.schema.json
├── tests/
│   ├── acceptance/
│   │   ├── __init__.py
│   │   ├── test_critical.py
│   │   └── test_restart.py
│   ├── integration/
│   │   ├── __init__.py
│   │   ├── test_api.py
│   │   └── test_postgres.py
│   ├── unit/
│   │   ├── __init__.py
│   │   ├── test_adapters.py
│   │   ├── test_fsm.py
│   │   ├── test_orchestrator.py
│   │   └── test_reservas.py
│   ├── __init__.py
│   ├── conftest.py
│   └── fixtures.py
├── validators/
│   ├── __init__.py
│   ├── custom.py
│   ├── diff.py
│   ├── lint.py
│   ├── schema.py
│   └── tests_runner.py
├── .dockerignore
├── .gitignore
├── Dockerfile
├── README.md
├── alembic.ini
├── docker-compose.yml
├── main.py
├── pyproject.toml
└── uv.lock
```

## Resultados de verificación y salida por caso

| Comando o prueba | Salida obtenida |
|---|---|
| Ruff | All checks passed! |
| mypy --strict | Success: no issues found in 53 source files |
| Alembic | 0001_nucleo_lab (head) |
| Unitarias | 17 passed in 0.21s |
| Integración | 5 passed in 4.63s |
| Aceptación | 23 passed in 17.98s |
| PostgreSQL | 16.16, pgvector 0.8.7, 21 tablas en el esquema de laboratorio. |
| Docker y HTTP | Imagen construida y migrador con salida 0. Arranque por etapas por el espacio disponible. La API se probó en su contenedor. |

El entorno de verificación suministró su CA al build como secreto temporal.
Los servicios compartieron la imagen del entregable. La API montó
en solo lectura los archivos core, intake y admin.

```text
POST /tareas -> 201 NINGUNA
POST /tareas -> 202 PRESUPUESTO
GET /admin/digest -> 200 valid=true
POST /admin/checkpoint -> 202
POST /admin/kill-switch -> 200 paused=true
POST /admin/kill-switch -> 200 paused=false
```

| Caso crítico | Resultado esperado |
|---|---|
| T07 | Se registra una retención de 200 MXN y el segundo intento se rechaza por saldo insuficiente. Quedan 100 MXN disponibles. |
| T08 | Se persiste `UNKNOWN` y la exposición, se consulta el recibo por clave y se confirma el costo real. Se emite un solo POST. |
| T09 | Duplicados conservan su resultado, el evento tardío pierde el CAS y las aristas inválidas y terminales se rechazan. |
| T10 | El nuevo lease incrementa el fence. El worker vencido pierde renovación, despacho y confirmación. |
| T11 | La política nueva invalida la autorización previa. Se requiere una autorización emitida para la versión activa. |
| T12 | El rol real prevalece sobre la declaración del sobre. PostgreSQL deniega el cambio de rol y la escritura de decisiones a identidades sin permiso. |
| T13 | Un PASS con criterios ausentes, mal tipados o de otra versión conserva `VERIFYING`. Un PASS completo permite `ACCEPTED`. |
| T16 | Los cambios parciales se revierten antes del commit. Una repetición después del commit conserva el registro original y evita duplicar efectos y cargos. |

### Unitarias

```text
PASSED tests/unit/test_adapters.py::test_bala_post_unico_y_get_reintenta
PASSED tests/unit/test_adapters.py::test_llm_escalamiento_especulativo
PASSED tests/unit/test_adapters.py::test_anclajes_git_local_y_gist_simulado
PASSED tests/unit/test_adapters.py::test_cantidad_de_tiers
PASSED tests/unit/test_fsm.py::test_transicion_valida
PASSED tests/unit/test_fsm.py::test_transicion_invalida
PASSED tests/unit/test_fsm.py::test_terminal_rechazada_aun_si_hay_arista[ACCEPTED]
PASSED tests/unit/test_fsm.py::test_terminal_rechazada_aun_si_hay_arista[ABANDONED]
PASSED tests/unit/test_orchestrator.py::test_c1_c2_c3_en_el_bucle
PASSED tests/unit/test_reservas.py::test_p1_p6[p1-reserva0-autonomo0]
PASSED tests/unit/test_reservas.py::test_p1_p6[p2-reserva1-autonomo1]
PASSED tests/unit/test_reservas.py::test_p1_p6[p3-reserva2-autonomo2]
PASSED tests/unit/test_reservas.py::test_p1_p6[p4-reserva3-autonomo3]
PASSED tests/unit/test_reservas.py::test_p1_p6[p5-reserva4-autonomo4]
PASSED tests/unit/test_reservas.py::test_p1_p6[p6-reserva5-autonomo5]
PASSED tests/unit/test_reservas.py::test_etapas_y_presupuesto
PASSED tests/unit/test_reservas.py::test_reservas_sin_dependencia_de_adapters
```



### Integración

```text
PASSED tests/integration/test_api.py::test_intake_y_admin_con_postgres
PASSED tests/integration/test_postgres.py::test_hash_chain_diez_entradas_y_deteccion_de_alteracion
PASSED tests/integration/test_postgres.py::test_estado_sql_y_compare_and_swap
PASSED tests/integration/test_postgres.py::test_presupuesto_cuenta_tope_tarea_e_idempotencia
PASSED tests/integration/test_postgres.py::test_checkpoint_doble_reintenta_solo_el_testigo_pendiente
```



### Aceptación

```text
PASSED tests/acceptance/test_critical.py::test_t09_duplicado_atrasado_invalido_y_terminal
PASSED tests/acceptance/test_critical.py::test_t10_fence_vencido_y_worker_viejo
PASSED tests/acceptance/test_critical.py::test_t12_acl_rechaza_identidad_falsificada
PASSED tests/acceptance/test_critical.py::test_t13_pass_sin_criterios_obligatorios
PASSED tests/acceptance/test_critical.py::test_t07_doble_gasto_concurrente_200_de_300
PASSED tests/acceptance/test_critical.py::test_t08_respuesta_perdida_unknown_y_conciliacion
PASSED tests/acceptance/test_critical.py::test_t11_cambio_de_politica_invalida_autorizacion
PASSED tests/acceptance/test_restart.py::test_t16_reinicio_intake[NINGUNA-antes_commit]
PASSED tests/acceptance/test_restart.py::test_t16_reinicio_intake[NINGUNA-despues_commit]
PASSED tests/acceptance/test_restart.py::test_t16_reinicio_intake[PROYECTO-antes_commit]
PASSED tests/acceptance/test_restart.py::test_t16_reinicio_intake[PROYECTO-despues_commit]
PASSED tests/acceptance/test_restart.py::test_t16_reinicio_inbox_y_cas[antes_commit]
PASSED tests/acceptance/test_restart.py::test_t16_reinicio_inbox_y_cas[despues_commit]
PASSED tests/acceptance/test_restart.py::test_t16_reinicio_claim_y_exposicion[antes_commit]
PASSED tests/acceptance/test_restart.py::test_t16_reinicio_claim_y_exposicion[despues_commit]
PASSED tests/acceptance/test_restart.py::test_t16_reinicio_recibo_y_confirmacion[antes_commit]
PASSED tests/acceptance/test_restart.py::test_t16_reinicio_recibo_y_confirmacion[despues_commit]
PASSED tests/acceptance/test_restart.py::test_t16_reinicio_presupuesto[reservar-antes_commit]
PASSED tests/acceptance/test_restart.py::test_t16_reinicio_presupuesto[reservar-despues_commit]
PASSED tests/acceptance/test_restart.py::test_t16_reinicio_presupuesto[confirmar-antes_commit]
PASSED tests/acceptance/test_restart.py::test_t16_reinicio_presupuesto[confirmar-despues_commit]
PASSED tests/acceptance/test_restart.py::test_t16_reinicio_presupuesto[liberar-antes_commit]
PASSED tests/acceptance/test_restart.py::test_t16_reinicio_presupuesto[liberar-despues_commit]
```

## Código completo

### `.dockerignore`

````text
.git
.venv
**/__pycache__
.*_cache
.env
.local-secrets
````

### `.github/workflows/ci.yml`

````yaml
name: CI
on: [push, pull_request]

permissions:
  contents: read

jobs:
  nucleo-ci:
    runs-on: ubuntu-latest
    timeout-minutes: 20
    env:
      NUCLEO_PROFILE: lab
      NUCLEO_PG_PORT: "55432"
    services:
      postgres:
        image: pgvector/pgvector:pg16
        env:
          POSTGRES_DB: nucleo
          POSTGRES_PASSWORD: nucleo-ci-ephemeral-postgres
          POSTGRES_INITDB_ARGS: "--auth-host=scram-sha-256"
        ports:
          - 55432:5432
        options: >-
          --health-cmd "pg_isready -h 127.0.0.1 -U postgres -d nucleo"
          --health-interval 3s --health-timeout 3s --health-retries 20
    steps:
      - uses: actions/checkout@v5
      - uses: astral-sh/setup-uv@v7
        with:
          version: "0.13.9"
          enable-cache: true
      - run: uv sync --locked --python 3.12
      - run: uv run --locked ruff check .
      - run: uv run --locked mypy --strict .
      - run: uv run --locked pytest tests/unit
      - name: Aprovisionar roles del servicio efímero
        run: |
          secret_dir="$RUNNER_TEMP/nucleo-secrets"
          uv run --locked python -m config.secrets "$secret_dir"
          printf '%s\n' nucleo-ci-ephemeral-postgres > "$secret_dir/postgres"
          export NUCLEO_SECRETS_DIR="$secret_dir"
          printf 'NUCLEO_SECRETS_DIR=%s\n' "$secret_dir" >> "$GITHUB_ENV"
          uv run --locked python -m migrations.bootstrap_roles
      - run: uv run --locked alembic upgrade head
      - run: uv run --locked pytest tests/integration
      - run: uv run --locked pytest tests/acceptance
      - run: uv run --locked alembic upgrade head
````

### `.gitignore`

````text
.venv/
__pycache__/
*.py[cod]
.mypy_cache/
.pytest_cache/
.ruff_cache/
.env
.local-secrets/
````

### `Dockerfile`

````dockerfile
FROM ghcr.io/astral-sh/uv:0.13.9 AS uv
FROM python:3.12-slim
WORKDIR /app
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
RUN --mount=type=bind,source=.,target=/src \
    --mount=type=bind,from=uv,source=/uv,target=/usr/local/bin/uv \
    --mount=type=secret,id=package_ca \
    cp -a /src/. . \
    && if [ -r /run/secrets/package_ca ]; then export SSL_CERT_FILE=/run/secrets/package_ca; fi \
    && uv sync --no-cache --locked --no-dev
CMD [".venv/bin/uvicorn", "main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8080"]
````

### `README.md`

````markdown
# Contexto II — El Núcleo

Esqueleto de semanas 1–2, perfil **lab**. La API persiste tareas, solicitudes,
inbox, outbox y auditoría en PostgreSQL 16 con pgvector. El contrato del bus es
Draft 2020-12, versión 1.0.0. El esquema HTTP de laboratorio está en
[schemas/intake.lab.schema.json](schemas/intake.lab.schema.json).

## Arranque

Usa Python 3.12, uv y Docker Compose v2. En Windows, ejecuta los comandos desde
WSL 2 con Docker Desktop integrado. El repositorio incluye el lock de uv.

~~~sh
python -m config.secrets
docker compose up -d --build
docker compose ps -a
export NUCLEO_PROFILE=lab
uv sync --locked --python 3.12
uv run --locked alembic upgrade head
uv run --locked alembic current
~~~

La API escucha en 127.0.0.1:8080 y PostgreSQL en 127.0.0.1:55432. El
aprovisionador inicial recibe cinco secretos distintos, cada uno montado como
archivo de solo lectura. La API recibe `core` como única identidad PostgreSQL
y dos credenciales HTTP independientes. El rol técnico `postgres` aprovisiona
y migra. Usa directorios por componente para asignar a `policy`, `executor`,
`verifier` y `audit` su secreto correspondiente al ejecutar sus adaptadores.
La migración está limitada a `nucleo_lab`.

Primero registra un proyecto en la base de laboratorio.

~~~sh
docker compose exec -T postgres psql -X -U postgres -d nucleo <<'SQL'
INSERT INTO nucleo_lab.projects
VALUES ('00000000-0000-0000-0000-000000000001', 'Demo', 'Probar intake', 'active', 300, 50)
ON CONFLICT (id) DO NOTHING;
SQL
~~~

Luego envía las dos solicitudes de ejemplo con la credencial de intake.

~~~sh
uv run --locked python - <<'PY'
from uuid import UUID

import httpx

from config.settings import Settings
from tests.fixtures import create_request

settings = Settings()
project = UUID("00000000-0000-0000-0000-000000000001")
headers = {"Authorization": "Bearer " + settings.secret("intake")}
with httpx.Client(base_url="http://127.0.0.1:8080", trust_env=False) as http:
    for amount, expected in ((0, 201), (5001, 202)):
        result = http.post("/tareas", json=create_request(project, amount), headers=headers)
        assert result.status_code == expected, result.text
        print(result.status_code, result.json()["reservation"])
PY
~~~

`POST /admin/kill-switch` recibe un objeto con `paused` booleano.
`GET /admin/digest` devuelve secuencia, hash y estado de la cadena.
`POST /admin/checkpoint` encola la cabeza verificada y devuelve el estado de
ambos testigos. Las tres rutas requieren el token `admin`.

El publicador se ejecuta con el rol `audit`, un clon Git dedicado con `origin`
privado, identidad y credenciales Git ya configuradas, más un gist público
existente y una credencial con acceso a ese gist.

~~~sh
uv run --locked python -m adapters.checkpoints \
  --git-dir /ruta/al/clon-privado \
  --gist-id ID_HEXADECIMAL \
  --gist-token-file /ruta/al/token
~~~

Los perfiles `bala` y `modelos` arrancan Redis sin persistencia y Ollama,
respectivamente. La integración del aviso Redis, los modelos y el ejecutor
contra Bala requiere el contrato operativo definitivo.

## Verificación y CI

~~~sh
uv run --locked ruff check .
uv run --locked mypy --strict .
uv run --locked pytest tests/unit
uv run --locked pytest tests/integration
uv run --locked pytest tests/acceptance
uv run --locked alembic upgrade head
~~~

Las pruebas de PostgreSQL crean y eliminan bases temporales con nombres propios
dentro de la instancia de laboratorio. El flujo `CI` repite los pasos en cada
push y pull request. En GitHub, configura un ruleset de la rama de integración
con el check requerido **nucleo-ci**. La regla se aplica en el repositorio de
destino.

## Decisiones de implementación

- La función pura del FSM prepara la transición a partir de un
  `StateSnapshot` con versión. El adaptador devuelve el resultado booleano del
  CAS. La tabla de laboratorio está en `config/lab.py`.
- La cola lógica de aprobaciones se materializa en `approval_requests` y
  `approval_decisions`. La auditoría usa `decision_log`. Los TTL se
  persisten al ingresar. Los flujos de decisión y vencimiento corresponden a
  la semana 3.
- La admisión reserva el tema para revisión si P1–P6 o el presupuesto lo
  exigen. Una tarea admitida pasa por los controles de coste en el despacho.
  Los asientos se expresan en centavos y el periodo usa America/Mexico_City.
  T07 ejercita la retención a nivel cuenta. El gasto de una tarea exige su
  retención vinculada y el tope de 50 MXN.
- Ante incertidumbre, el ejecutor conserva un recibo `UNKNOWN` y la exposición.
  La conciliación consulta el recibo por `effect_key`. Si el resultado sigue
  indeterminado, el cargo se mantiene pendiente.
- asyncpg ejecuta el SQL explícito. SQLAlchemy con el extra asyncio abre la
  conexión de Alembic. jsonschema valida el contrato, PyYAML carga los permisos,
  httpx realiza HTTP, pydantic-settings lee configuración y Uvicorn sirve
  FastAPI.

## Pendientes del consolidado

- TODO(v0.5) Incorporar la matriz normativa de transiciones y cotejar el DDL
  completo con la migración de laboratorio de 21 tablas.
- TODO(v0.5) Cargar los permisos autorizados y derivar los hechos de intake de
  la política y del mandato. El laboratorio usa un emisor de confianza.
- TODO(Bala) Confirmar rutas, identidades, campos de recibo, payloads pendientes
  del bus y garantías de fencing e idempotencia aplicadas por el receptor.
  Esas garantías cubren la ventana entre el claim confirmado en PostgreSQL y
  el envío HTTP.
````

### `adapters/__init__.py`

````python
"""adapters."""
````

### `adapters/bala_http.py`

````python
import asyncio
from typing import cast
from urllib.parse import quote

import httpx

from core.data import Document
from interfaces.ports import Effect


class BalaHTTP:
    """Adaptador configurable. La codificación del recibo es la del laboratorio."""

    def __init__(self, client: httpx.AsyncClient, execute_path: str, receipt_template: str) -> None:
        if not execute_path.startswith("/") or execute_path.startswith("//"):
            raise ValueError("Se requiere una ruta local de despacho")
        if (
            not receipt_template.startswith("/")
            or receipt_template.startswith("//")
            or receipt_template.count("{effect_key}") != 1
        ):
            raise ValueError("Se requiere una ruta local de recibo con {effect_key}")
        self.client = client
        self.execute_path = execute_path
        self.receipt_template = receipt_template

    @staticmethod
    def _decode(response: httpx.Response) -> Document | None:
        if not response.is_success:
            return None
        try:
            body = response.json()
        except ValueError:
            return None
        return cast(Document, body) if isinstance(body, dict) else None

    async def execute(self, effect: Effect) -> Document | None:
        # TODO(Bala): contrastar formato y semántica con el receptor real.
        try:
            response = await self.client.post(
                self.execute_path,
                headers={"Idempotency-Key": effect.effect_key},
                json={
                    "action_id": str(effect.action_id),
                    "effect_key": effect.effect_key,
                    "fence": effect.fence,
                    "policy_version": effect.policy_version,
                    "payload_hash": effect.payload_hash,
                    "payload": effect.payload,
                },
                follow_redirects=False,
            )
        except httpx.TransportError:
            return None
        return self._decode(response)

    async def receipt(self, effect: Effect) -> Document | None:
        path = self.receipt_template.replace("{effect_key}", quote(effect.effect_key, safe=""))
        for delay in (0.0, 0.1, 0.2):
            if delay:
                await asyncio.sleep(delay)
            try:
                response = await self.client.get(path, follow_redirects=False)
            except httpx.TransportError:
                continue
            if response.status_code not in {408, 429} and response.status_code < 500:
                return self._decode(response)
        return None
````

### `adapters/checkpoints.py`

````python
from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path
from typing import Protocol

import asyncpg
import httpx

from adapters.postgres_common import exclusive
from adapters.postgres_log import PostgresDecisionLog
from config.settings import Settings
from core.data import canonical
from interfaces.ports import Head

ANCHOR_LOCK = 80214


class Sink(Protocol):
    async def put(self, head: Head) -> None: ...


def anchor_file(head: Head) -> tuple[str, str]:
    if head.seq < 1 or re.fullmatch(r"[a-f0-9]{64}", head.hash) is None:
        raise ValueError("Checkpoint inválido")
    return f"{head.seq}-{head.hash}.json", canonical({"seq": head.seq, "hash": head.hash}) + "\n"


class Checkpoints:
    def __init__(self, pool: asyncpg.Pool) -> None:
        self.pool = pool
        self.log = PostgresDecisionLog(pool)

    async def request(self) -> Head | None:
        head = await self.log.head()
        if not head.seq:
            return None
        if not await self.log.verificar_cadena(head):
            raise ValueError("Cadena inválida")
        await self.pool.execute(
            """INSERT INTO nucleo_lab.review_checkpoints (log_seq,entry_hash)
               VALUES ($1,$2) ON CONFLICT DO NOTHING""",
            head.seq,
            head.hash,
        )
        return head

    async def status(self, head: Head) -> dict[str, bool]:
        rows = await self.pool.fetch(
            "SELECT sink FROM nucleo_lab.audit_anchors WHERE log_seq=$1 AND entry_hash=$2",
            head.seq,
            head.hash,
        )
        acknowledged = {row["sink"] for row in rows}
        return {sink: sink in acknowledged for sink in ("git", "gist")}

    async def replicate(self, git: Sink, gist: Sink) -> dict[int, dict[str, bool]]:
        rows = await self.pool.fetch(
            """
            SELECT c.log_seq,c.entry_hash FROM nucleo_lab.review_checkpoints c
            WHERE (SELECT count(*) FROM nucleo_lab.audit_anchors a
                   WHERE a.log_seq=c.log_seq AND a.entry_hash=c.entry_hash) < 2
            ORDER BY c.log_seq
            """
        )
        status: dict[int, dict[str, bool]] = {}
        for row in rows:
            head = Head(row["log_seq"], row["entry_hash"])
            if not await self.log.verificar_cadena(head):
                raise ValueError("Cadena inválida para el checkpoint")
            result: dict[str, bool] = {}
            async with self.pool.acquire() as conn, conn.transaction():
                await exclusive(conn, ANCHOR_LOCK)
                for name, witness in (("git", git), ("gist", gist)):
                    if await conn.fetchval(
                        """SELECT 1 FROM nucleo_lab.audit_anchors
                           WHERE log_seq=$1 AND entry_hash=$2 AND sink=$3""",
                        head.seq,
                        head.hash,
                        name,
                    ):
                        result[name] = True
                        continue
                    try:
                        await witness.put(head)
                    except (OSError, ValueError, RuntimeError, TimeoutError, httpx.HTTPError):
                        result[name] = False
                        continue
                    await conn.execute(
                        """INSERT INTO nucleo_lab.audit_anchors (log_seq,entry_hash,sink)
                           VALUES ($1,$2,$3)""",
                        head.seq,
                        head.hash,
                        name,
                    )
                    result[name] = True
            status[head.seq] = result
        return status


class GitWitness:
    def __init__(self, private_clone: Path) -> None:
        self.clone = private_clone

    async def _git(self, *arguments: str) -> str:
        proc = await asyncio.create_subprocess_exec(
            "git",
            "-C",
            str(self.clone),
            *arguments,
            env=None,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        try:
            stdout, _ = await asyncio.wait_for(proc.communicate(), 20)
        except TimeoutError:
            if proc.returncode is None:
                proc.kill()
            await proc.communicate()
            raise
        if proc.returncode != 0:
            raise RuntimeError(f"Falló git {arguments[0]}")
        return stdout.decode("utf-8")

    async def put(self, head: Head) -> None:
        filename, body = anchor_file(head)
        path = self.clone / filename
        if path.is_symlink():
            raise ValueError("Destino Git no admitido")
        if path.exists() and path.read_text(encoding="utf-8") != body:
            raise ValueError("Checkpoint Git distinto para la misma clave")
        # Respeta un clon exclusivo configurado por el operador con origin privado.
        with path.open("w", encoding="utf-8", newline="\n") as output:
            output.write(body)
        if await self._git("status", "--porcelain", "--", filename):
            await self._git("add", "--", filename)
            await self._git("commit", "--only", "-m", f"Checkpoint {head.seq}", "--", filename)
        await self._git("push", "origin", "HEAD")


class GistWitness:
    def __init__(self, client: httpx.AsyncClient, gist_id: str) -> None:
        if re.fullmatch(r"[a-f0-9]+", gist_id) is None:
            raise ValueError("ID de gist inválido")
        self.client = client
        self.path = f"/gists/{gist_id}"

    async def put(self, head: Head) -> None:
        filename, content = anchor_file(head)
        current = await self.client.get(self.path)
        current.raise_for_status()
        data = current.json()
        if data.get("public") is not True:
            raise ValueError("El gist configurado debe ser público")
        existing = data["files"].get(filename)
        if existing is not None:
            if existing.get("content") != content:
                raise ValueError("Checkpoint Gist distinto para la misma clave")
            return
        result = await self.client.patch(
            self.path, json={"files": {filename: {"content": content}}}
        )
        result.raise_for_status()
        if result.json()["files"].get(filename, {}).get("content") != content:
            raise ValueError("GitHub no confirmó el contenido del anclaje")


async def publish(git_dir: Path, gist_id: str, token_file: Path) -> bool:
    token = token_file.read_text(encoding="utf-8").strip()
    if not token:
        raise ValueError("Token Gist vacío")
    async with (
        asyncpg.create_pool(Settings().pg_url("audit"), min_size=1, max_size=2) as pool,
        httpx.AsyncClient(
            base_url="https://api.github.com",
            timeout=15,
            headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
        ) as client,
    ):
        status = await Checkpoints(pool).replicate(
            GitWitness(git_dir), GistWitness(client, gist_id)
        )
    print(json.dumps(status, sort_keys=True))
    return all(all(result.values()) for result in status.values())


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--git-dir", type=Path, required=True)
    parser.add_argument("--gist-id", required=True)
    parser.add_argument("--gist-token-file", type=Path, required=True)
    args = parser.parse_args()
    raise SystemExit(
        0 if asyncio.run(publish(args.git_dir, args.gist_id, args.gist_token_file)) else 1
    )
````

### `adapters/llm_router.py`

````python
from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass

import httpx

from interfaces.ports import LLMProvider


@dataclass(frozen=True)
class OllamaProvider:
    client: httpx.AsyncClient
    model: str

    async def generate(self, prompt: str) -> str:
        response = await self.client.post(
            "/api/generate",
            json={"model": self.model, "prompt": prompt, "stream": False},
        )
        response.raise_for_status()
        text = response.json().get("response")
        if not isinstance(text, str):
            raise ValueError("Respuesta Ollama inválida")
        return text


class LLMRouter:
    def __init__(
        self,
        tiers: tuple[LLMProvider, LLMProvider, LLMProvider],
        acceptable: Callable[[str], bool],
        *,
        speculate_after: float | None = None,
    ) -> None:
        if speculate_after is not None and speculate_after <= 0:
            raise ValueError("La demora de escalamiento debe ser positiva")
        self.tiers = tiers
        self.acceptable = acceptable
        # Configurar solo si el mandato autoriza consumir dos tiers a la vez.
        self.speculate_after = speculate_after

    async def generate(self, prompt: str) -> str:
        active = {asyncio.create_task(self.tiers[0].generate(prompt)): 0}
        next_tier = 1
        try:
            while active:
                timeout = self.speculate_after if next_tier < len(self.tiers) else None
                done, _ = await asyncio.wait(
                    active,
                    timeout=timeout,
                    return_when=asyncio.FIRST_COMPLETED,
                )
                for task in sorted(done, key=active.__getitem__):
                    del active[task]
                    try:
                        output = task.result()
                    except (httpx.HTTPError, ValueError, TimeoutError):
                        continue
                    if self.acceptable(output):
                        return output
                if (not done or not active) and next_tier < len(self.tiers):
                    task = asyncio.create_task(self.tiers[next_tier].generate(prompt))
                    active[task] = next_tier
                    next_tier += 1
        finally:
            for task in active:
                task.cancel()
            await asyncio.gather(*active, return_exceptions=True)
        raise ValueError("Ningún tier produjo una respuesta admisible")
````

### `adapters/postgres_budget.py`

````python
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
    ) -> UUID:
        if money(monto) == 0:
            raise ValueError("La retención debe ser positiva")
        async with self.pool.acquire() as conn, conn.transaction():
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

### `adapters/postgres_common.py`

````python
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

### `adapters/postgres_execution.py`

````python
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
                """SELECT a.*, t.estado, c.enabled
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
            if row["estado"] != "RUNNING" or await paused(conn):
                raise PermissionError("La tarea o el mandato no permiten despachar")
            if (
                not row["enabled"]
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

### `adapters/postgres_log.py`

````python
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

### `adapters/postgres_store.py`

````python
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
               VALUES ($1,$2,$3,$4,$5,$6,'CREATED',$7)""",
            task_id,
            UUID(event["trace_id"]),
            project_id,
            event["mandate_version"],
            event["policy_version"],
            artifact,
            digest,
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

### `alembic.ini`

````ini
[alembic]
script_location = %(here)s/migrations
prepend_sys_path = .
path_separator = os
````

### `api/__init__.py`

````python
"""api."""
````

### `api/admin.py`

````python
from typing import Annotated

from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, ConfigDict

from adapters.checkpoints import Checkpoints
from adapters.postgres_log import PostgresDecisionLog
from adapters.postgres_store import PostgresStore
from api.auth import require_bearer


class Pause(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid")
    paused: bool


def make_router(
    store: PostgresStore,
    log: PostgresDecisionLog,
    checkpoints: Checkpoints,
    token: str,
) -> APIRouter:
    router = APIRouter(prefix="/admin")

    @router.post("/kill-switch")
    async def kill_switch(
        data: Pause,
        authorization: Annotated[str | None, Header()] = None,
    ) -> dict[str, int | bool]:
        require_bearer(authorization, token)
        return {"paused": data.paused, "blocked_tasks": await store.kill_switch(data.paused)}

    @router.post("/checkpoint", status_code=202)
    async def checkpoint(
        authorization: Annotated[str | None, Header()] = None,
    ) -> dict[str, object]:
        require_bearer(authorization, token)
        try:
            head = await checkpoints.request()
        except ValueError as error:
            raise HTTPException(409, str(error)) from error
        if head is None:
            raise HTTPException(409, "El log no tiene entradas")
        return {"seq": head.seq, "hash": head.hash, "witnesses": await checkpoints.status(head)}

    @router.get("/digest")
    async def digest(authorization: Annotated[str | None, Header()] = None) -> dict[str, object]:
        require_bearer(authorization, token)
        head = await log.head()
        return {"seq": head.seq, "hash": head.hash, "valid": await log.verificar_cadena(head)}

    return router
````

### `api/auth.py`

````python
from secrets import compare_digest

from fastapi import HTTPException


def require_bearer(header: str | None, token: str) -> None:
    if header is None or not compare_digest(header.encode("utf-8"), f"Bearer {token}".encode()):
        raise HTTPException(401, "Credencial inválida", headers={"WWW-Authenticate": "Bearer"})
````

### `api/intake.py`

````python
from typing import Annotated
from uuid import UUID

from asyncpg import UniqueViolationError
from fastapi import APIRouter, Header, HTTPException, Request
from fastapi.responses import JSONResponse
from jsonschema import ValidationError

from api.auth import require_bearer
from core.budget import MXN
from core.data import Conflict
from core.reservas import (
    Etapa,
    HechosDecision,
    IntentoDecision,
    ReservaTipo,
    evaluar_con_presupuesto,
)
from interfaces.ports import BudgetStore, TaskStore
from validators.schema import Schema202012


def make_router(
    store: TaskStore,
    budget: BudgetStore,
    intake_schema: Schema202012,
    bus: Schema202012,
    token: str,
    producer_id: str,
) -> APIRouter:
    router = APIRouter()

    @router.post("/tareas", status_code=201, responses={202: {"description": "En aprobación"}})
    async def submit(
        request: Request,
        authorization: Annotated[str | None, Header()] = None,
    ) -> JSONResponse:
        require_bearer(authorization, token)
        try:
            body = await request.json()
            intake_schema.validate(body)
            event = body["event"]
            bus.validate(event)
            if event["event_type"] != "task.created":
                raise ValueError("Solo se admite task.created")
            if event["producer_id"] != producer_id or event["producer_role"] != "core":
                raise HTTPException(403, "Productor ajeno a la credencial de intake")
            task_id = UUID(event["task_id"])
            if (
                task_id != UUID(event["aggregate_id"])
                or event["aggregate_version"] != 1
                or event["attempt_id"] is not None
            ):
                raise ValueError("Identidad o versión inicial de tarea incompatible")
            amount = event["payload"]["cost_ceiling"]
            if amount["currency"] != MXN:
                raise ValueError("La cuenta de laboratorio opera en MXN")
            for version in (event["policy_version"], event["mandate_version"]):
                if type(version) is not int or version >= 2**31:
                    raise ValueError("Versión fuera del intervalo PostgreSQL INTEGER")
            size = event["payload"]["spec_ref"]["size_bytes"]
            if type(size) is not int or size >= 2**63:
                raise ValueError("Tamaño de artefacto fuera del intervalo PostgreSQL BIGINT")
            # El emisor autenticado de laboratorio aporta hechos ya interpretados.
            # TODO(v0.5): derivarlos de mandato, política y acción en el adaptador definitivo.
            intent = IntentoDecision(
                UUID(event["project_id"]),
                task_id,
                amount["minor_units"],
                HechosDecision(**body["intent"]["facts"]),
                body["intent"]["irreversible"],
            )
            reservation = await evaluar_con_presupuesto(budget, intent, Etapa.PRE_LLM)
            result = await store.submit(body, reservation)
        except ValidationError as error:
            location = "/".join(map(str, error.absolute_path))
            raise HTTPException(422, f"{location} {error.message}".strip()) from error
        except (Conflict, UniqueViolationError) as error:
            raise HTTPException(409, "Conflicto de identidad, mandato o política") from error
        except ValueError as error:
            raise HTTPException(422, str(error)) from error
        return JSONResponse(
            {
                "id": str(result.id),
                "task_id": str(result.task_id),
                "reservation": result.reservation.value,
            },
            status_code=201 if result.reservation is ReservaTipo.NINGUNA else 202,
        )

    return router
````

### `config/__init__.py`

````python
"""config."""
````

### `config/lab.py`

````python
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
        State.RECONCILING: frozenset({State.BLOCKED}),
        State.VERIFYING: frozenset({State.ACCEPTED}),
    }
)
````

### `config/permissions.yaml`

````yaml
# Configuración de laboratorio. TODO(v0.5): cargar el catálogo autorizado.
version: 1
actions:
  lab.record: [executor]
  bus.task.state_changed: [core]
  bus.approval.decided: [policy, human_gateway]
````

### `config/policy.py`

````python
from pathlib import Path

import yaml

from core.permissions import Permissions


def load_permissions(path: Path) -> Permissions:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or set(data) != {"version", "actions"}:
        raise ValueError("Se requieren version y actions en YAML")
    version, actions = data["version"], data["actions"]
    if type(version) is not int or version < 1 or not isinstance(actions, dict):
        raise ValueError("Configuración de permisos inválida")
    allowed: dict[str, frozenset[str]] = {}
    for action, roles in actions.items():
        if (
            not isinstance(action, str)
            or not action
            or not isinstance(roles, list)
            or not all(isinstance(role, str) and role for role in roles)
        ):
            raise ValueError("Cada acción debe enumerar sus roles")
        allowed[action] = frozenset(roles)
    return Permissions(version, allowed)
````

### `config/secrets.py`

````python
import os
import secrets
from pathlib import Path

ROLES = ("core", "policy", "executor", "verifier", "audit")
FILES = ("postgres", *ROLES, "intake", "admin")


def generate(directory: Path) -> None:
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    for name in FILES:
        try:
            descriptor = os.open(directory / name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        except FileExistsError:
            continue
        with os.fdopen(descriptor, "w", encoding="utf-8") as file:
            file.write(secrets.token_urlsafe(32) + "\n")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path, nargs="?", default=Path(".local-secrets"))
    generate(parser.parse_args().directory)
````

### `config/settings.py`

````python
from pathlib import Path
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="NUCLEO_", extra="ignore")

    # TODO(v0.5): habilitar otro perfil con DDL, matriz y contratos aprobados.
    profile: Literal["lab"]
    pg_host: str = "127.0.0.1"
    pg_port: int = 55432
    pg_database: str = "nucleo"
    secrets_dir: Path = Path(".local-secrets")
    producer_id: str = "nucleo.lab"

    def secret(self, name: str) -> str:
        value = (self.secrets_dir / name).read_text(encoding="utf-8").strip()
        if not value:
            raise ValueError(f"Secreto vacío: {name}")
        return value

    def pg_url(self, role: str, *, sqlalchemy: bool = False) -> str:
        from urllib.parse import quote

        scheme = "postgresql+asyncpg" if sqlalchemy else "postgresql"
        password = quote(self.secret(role), safe="")
        return f"{scheme}://{role}:{password}@{self.pg_host}:{self.pg_port}/{self.pg_database}"
````

### `core/__init__.py`

````python
"""core."""
````

### `core/approval.py`

````python
from datetime import timedelta
from enum import StrEnum

from core.reservas import ReservaTipo


class ApprovalState(StrEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"
    SUPERSEDED = "SUPERSEDED"


TTL = {
    ReservaTipo.PRESUPUESTO: timedelta(hours=24),
    ReservaTipo.PROYECTO: timedelta(hours=72),
}
````

### `core/budget.py`

````python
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

### `core/data.py`

````python
from __future__ import annotations

import hashlib
import json
from typing import Any

type Document = dict[str, Any]


def canonical(document: Document) -> str:
    return json.dumps(
        document, sort_keys=True, separators=(",", ":"), ensure_ascii=False, allow_nan=False
    )


def sha256(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class Conflict(ValueError):
    """Una identidad o versión ya está vinculada a otros datos."""
````

### `core/fsm.py`

````python
from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from enum import StrEnum
from types import MappingProxyType
from uuid import UUID


class State(StrEnum):
    CREATED = "CREATED"
    READY = "READY"
    ASSIGNED = "ASSIGNED"
    RUNNING = "RUNNING"
    WAITING_APPROVAL = "WAITING_APPROVAL"
    RECONCILING = "RECONCILING"
    VERIFYING = "VERIFYING"
    CORRECTING = "CORRECTING"
    BLOCKED = "BLOCKED"
    ACCEPTED = "ACCEPTED"
    ABANDONED = "ABANDONED"


TERMINAL = frozenset({State.ACCEPTED, State.ABANDONED})
type TransitionTable = Mapping[State, frozenset[State]]

# TODO(v0.5): incorporar la matriz normativa cuando se reciba.
ALLOWED_TRANSITIONS: TransitionTable = MappingProxyType({})


@dataclass(frozen=True)
class StateSnapshot:
    state: State
    version: int


@dataclass(frozen=True)
class Transition:
    task_id: UUID
    current: StateSnapshot
    target: State
    reason_code: str
    reason: str


def transition(
    task_id: UUID,
    from_state: StateSnapshot,
    to_state: State,
    reason_code: str,
    reason: str,
    *,
    allowed: TransitionTable = ALLOWED_TRANSITIONS,
) -> Transition | None:
    if from_state.version < 1 or from_state.state in TERMINAL:
        return None
    if to_state not in allowed.get(from_state.state, frozenset()):
        return None
    return Transition(task_id, from_state, to_state, reason_code, reason)
````

### `core/orchestrator.py`

````python
from __future__ import annotations

import asyncio

from core.reservas import Etapa, IntentoDecision, ReservaTipo, aplica, evaluar_con_presupuesto
from interfaces.ports import BudgetStore, DecisionLog, LLMProvider, Workflow


class Orchestrator:
    def __init__(
        self,
        workflow: Workflow,
        llm: LLMProvider,
        budgets: BudgetStore,
        log: DecisionLog,
    ) -> None:
        self.workflow = workflow
        self.llm = llm
        self.budgets = budgets
        self.log = log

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

### `core/permissions.py`

````python
from dataclasses import dataclass

from core.data import Document


@dataclass(frozen=True)
class Principal:
    id: str
    role: str


@dataclass(frozen=True)
class Permissions:
    version: int
    actions: dict[str, frozenset[str]]

    def allows(self, action: str, role: str) -> bool:
        return role in self.actions.get(action, frozenset())

    def require_event(self, principal: Principal, event: Document) -> None:
        if (
            principal.id != event["producer_id"]
            or principal.role != event["producer_role"]
            or not self.allows(f"bus.{event['event_type']}", principal.role)
        ):
            raise PermissionError("El principal autenticado no puede emitir este evento")
````

### `core/reservas.py`

````python
from __future__ import annotations

from dataclasses import dataclass, replace
from enum import StrEnum
from typing import TYPE_CHECKING
from uuid import UUID

from core.budget import Budget, BudgetUnavailable, money

if TYPE_CHECKING:
    from interfaces.ports import BudgetStore


class ReservaTipo(StrEnum):
    NINGUNA = "NINGUNA"
    PRESUPUESTO = "PRESUPUESTO"
    PROYECTO = "PROYECTO"


class Etapa(StrEnum):
    PRE_LLM = "PRE_LLM"
    POST_PLAN = "POST_PLAN"
    PRE_ACCION = "PRE_ACCION"


@dataclass(frozen=True)
class HechosDecision:
    flujo_recurrente: bool = False
    flujo_en_mandato: bool = False
    cambio_material_objetivo: bool = False
    cambio_material_entregable: bool = False
    obligacion_externa: bool = False
    obligacion_preautorizada: bool = False
    cambio_prioridad_interproyecto: bool = False
    cancela_proyecto: bool = False
    suprime_proyecto: bool = False
    cambia_invariantes: bool = False
    cambia_identidad: bool = False
    cambia_seguridad: bool = False


@dataclass(frozen=True)
class IntentoDecision:
    project_id: UUID
    task_id: UUID
    costo_centavos: int
    hechos: HechosDecision
    irreversible: bool = False
    presupuesto: Budget | None = None

    def __post_init__(self) -> None:
        money(self.costo_centavos)


def p1(hechos: HechosDecision) -> bool:
    return hechos.flujo_recurrente and not hechos.flujo_en_mandato


def p2(hechos: HechosDecision) -> bool:
    return hechos.cambio_material_objetivo or hechos.cambio_material_entregable


def p3(hechos: HechosDecision) -> bool:
    return hechos.obligacion_externa and not hechos.obligacion_preautorizada


def p4(hechos: HechosDecision) -> bool:
    return hechos.cambio_prioridad_interproyecto


def p5(hechos: HechosDecision) -> bool:
    return hechos.cancela_proyecto or hechos.suprime_proyecto


def p6(hechos: HechosDecision) -> bool:
    return hechos.cambia_invariantes or hechos.cambia_identidad or hechos.cambia_seguridad


PREDICADOS = (p1, p2, p3, p4, p5, p6)


def aplica(intento: IntentoDecision, etapa: Etapa) -> bool:
    match etapa:
        case Etapa.PRE_LLM:
            return True
        case Etapa.POST_PLAN:
            return intento.costo_centavos > 1_000
        case Etapa.PRE_ACCION:
            return intento.costo_centavos > 10_000 or intento.irreversible


def evaluar(intento: IntentoDecision, etapa: Etapa) -> ReservaTipo:
    if not aplica(intento, etapa):
        return ReservaTipo.NINGUNA
    if any(predicado(intento.hechos) for predicado in PREDICADOS):
        return ReservaTipo.PROYECTO
    if intento.costo_centavos and (
        intento.presupuesto is None or not intento.presupuesto.allows(intento.costo_centavos)
    ):
        return ReservaTipo.PRESUPUESTO
    return ReservaTipo.NINGUNA


async def evaluar_con_presupuesto(
    store: BudgetStore,
    intento: IntentoDecision,
    etapa: Etapa,
) -> ReservaTipo:
    if not aplica(intento, etapa):
        return ReservaTipo.NINGUNA
    try:
        budget = (
            await store.snapshot(intento.project_id, intento.task_id)
            if (intento.costo_centavos)
            else None
        )
    except BudgetUnavailable:
        budget = None
    return evaluar(replace(intento, presupuesto=budget), etapa)
````

### `docker-compose.yml`

````yaml
x-nucleo-image: &nucleo-image ${COMPOSE_PROJECT_NAME:-nucleo}-app:lab

x-nucleo-env: &nucleo-env
  NUCLEO_PROFILE: lab
  NUCLEO_PG_HOST: postgres
  NUCLEO_PG_PORT: "5432"
  NUCLEO_SECRETS_DIR: /run/secrets

services:
  postgres:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_DB: nucleo
      POSTGRES_PASSWORD_FILE: /run/secrets/postgres
      POSTGRES_INITDB_ARGS: "--auth-host=scram-sha-256"
    secrets: [postgres]
    volumes:
      - pgdata:/var/lib/postgresql/data
    ports:
      - "127.0.0.1:${NUCLEO_PG_PORT:-55432}:5432"
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -h 127.0.0.1 -U postgres -d nucleo"]
      interval: 3s
      timeout: 3s
      retries: 20

  migrate:
    image: *nucleo-image
    build: .
    environment: *nucleo-env
    command: ["sh", "-ec", ".venv/bin/python -m migrations.bootstrap_roles && .venv/bin/alembic upgrade head"]
    depends_on:
      postgres:
        condition: service_healthy
    secrets: [postgres, core, policy, executor, verifier, audit]

  api:
    image: *nucleo-image
    pull_policy: never
    environment: *nucleo-env
    depends_on:
      migrate:
        condition: service_completed_successfully
    secrets: [core, intake, admin]
    ports:
      - "127.0.0.1:${NUCLEO_API_PORT:-8080}:8080"

  redis:
    image: redis:7-alpine
    profiles: [bala]
    command: ["redis-server", "--save", "", "--appendonly", "no"]

  ollama:
    image: ollama/ollama:latest
    profiles: [modelos]
    volumes:
      - models:/root/.ollama

secrets:
  postgres:
    file: ./.local-secrets/postgres
  core:
    file: ./.local-secrets/core
  policy:
    file: ./.local-secrets/policy
  executor:
    file: ./.local-secrets/executor
  verifier:
    file: ./.local-secrets/verifier
  audit:
    file: ./.local-secrets/audit
  intake:
    file: ./.local-secrets/intake
  admin:
    file: ./.local-secrets/admin

volumes:
  pgdata:
  models:
````

### `interfaces/__init__.py`

````python
"""interfaces."""
````

### `interfaces/ports.py`

````python
from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol
from uuid import UUID

from core.budget import Budget
from core.data import Document
from core.fsm import State, StateSnapshot
from core.reservas import IntentoDecision, ReservaTipo


@dataclass(frozen=True)
class Submission:
    id: UUID
    task_id: UUID
    reservation: ReservaTipo


@dataclass(frozen=True)
class Head:
    seq: int
    hash: str


@dataclass(frozen=True)
class Effect:
    action_id: UUID
    effect_key: str
    fence: int
    policy_version: int
    payload: Document
    payload_hash: str


class BalaClient(Protocol):
    async def execute(self, effect: Effect) -> Document | None: ...
    async def receipt(self, effect: Effect) -> Document | None: ...


class DecisionLog(Protocol):
    async def registrar(self, evento: Document) -> str: ...
    async def verificar_cadena(self, checkpoint: Head | None = None) -> bool: ...
    async def head(self) -> Head: ...


class LLMProvider(Protocol):
    async def generate(self, prompt: str) -> str: ...


class TaskStore(Protocol):
    async def submit(self, request: Document, reservation: ReservaTipo) -> Submission: ...

    async def get(self, task_id: UUID) -> StateSnapshot | None: ...

    async def transition(
        self,
        task_id: UUID,
        from_state: StateSnapshot,
        to_state: State,
        reason_code: str,
        reason: str,
    ) -> bool: ...


class BudgetStore(Protocol):
    async def snapshot(self, project_id: UUID, task_id: UUID | None) -> Budget: ...

    async def reservar(
        self,
        project_id: UUID,
        monto: int,
        action_id: UUID,
        *,
        task_id: UUID | None = None,
    ) -> UUID: ...

    async def confirmar(self, reservation_id: UUID, costo_real: int) -> None: ...
    async def liberar(self, reservation_id: UUID) -> None: ...


@dataclass(frozen=True)
class Work:
    prompt: str
    intent: IntentoDecision


@dataclass(frozen=True)
class Plan:
    intent: IntentoDecision
    actions: tuple[IntentoDecision, ...]


class Workflow(Protocol):
    async def perceive(self) -> Work | None: ...
    async def interpret(self, work: Work, output: str) -> Plan: ...
    async def request_approval(self, intent: IntentoDecision, kind: ReservaTipo) -> None: ...
    async def act(self, intent: IntentoDecision) -> Document: ...
````

### `main.py`

````python
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

import asyncpg
from fastapi import FastAPI

from adapters.checkpoints import Checkpoints
from adapters.postgres_budget import PostgresBudget
from adapters.postgres_log import PostgresDecisionLog
from adapters.postgres_store import PostgresStore
from api import admin, intake
from config.lab import LAB_TRANSITIONS
from config.settings import Settings
from validators.schema import Schema202012

SCHEMAS = Path(__file__).resolve().parent / "schemas"


def configure_app(pool: asyncpg.Pool, settings: Settings) -> FastAPI:
    bus = Schema202012(SCHEMAS / "event-bus.schema.json")
    store = PostgresStore(pool, LAB_TRANSITIONS, bus)
    intake_token, admin_token = settings.secret("intake"), settings.secret("admin")
    if intake_token == admin_token:
        raise ValueError("Intake y administración requieren credenciales distintas")
    app = FastAPI(title="Contexto II — El Núcleo", version="0.5.0-lab")
    app.include_router(
        intake.make_router(
            store,
            PostgresBudget(pool),
            Schema202012(SCHEMAS / "intake.lab.schema.json"),
            bus,
            intake_token,
            settings.producer_id,
        )
    )
    app.include_router(
        admin.make_router(store, PostgresDecisionLog(pool), Checkpoints(pool), admin_token)
    )
    return app


def create_app() -> FastAPI:
    settings = Settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with asyncpg.create_pool(settings.pg_url("core"), min_size=1, max_size=8) as pool:
            app.mount("/", configure_app(pool, settings))
            yield

    return FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
````

### `migrations/__init__.py`

````python
"""migrations."""
````

### `migrations/bootstrap_roles.py`

````python
import asyncio

import asyncpg

from config.secrets import ROLES
from config.settings import Settings


async def bootstrap(settings: Settings) -> None:
    passwords = {role: settings.secret(role) for role in ROLES}
    if len(set(passwords.values()) | {settings.secret("postgres")}) != len(ROLES) + 1:
        raise ValueError("Cada identidad debe tener su propio secreto")
    conn = await asyncpg.connect(settings.pg_url("postgres"))
    try:
        async with conn.transaction():
            for role, password in passwords.items():
                existing = await conn.fetchval("SELECT 1 FROM pg_roles WHERE rolname=$1", role)
                if existing:
                    # La rotación es una operación explícita.
                    test = await asyncpg.connect(settings.pg_url(role))
                    await test.close()
                    continue
                literal = await conn.fetchval("SELECT quote_literal($1::text)", password)
                await conn.execute(
                    f'CREATE ROLE "{role}" LOGIN NOINHERIT NOSUPERUSER NOCREATEDB '
                    f"NOCREATEROLE NOREPLICATION NOBYPASSRLS PASSWORD {literal}"
                )
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(bootstrap(Settings()))
````

### `migrations/env.py`

````python
import asyncio

from alembic import context
from sqlalchemy import Connection, pool
from sqlalchemy.ext.asyncio import create_async_engine

from config.settings import Settings


def migrate(connection: Connection) -> None:
    context.configure(connection=connection, version_table="alembic_version_nucleo_lab")
    with context.begin_transaction():
        context.run_migrations()


async def main() -> None:
    if context.is_offline_mode():
        raise RuntimeError("La migración de laboratorio requiere una conexión PostgreSQL")
    engine = create_async_engine(
        Settings().pg_url("postgres", sqlalchemy=True), poolclass=pool.NullPool
    )
    try:
        async with engine.connect() as connection:
            await connection.run_sync(migrate)
    finally:
        await engine.dispose()


asyncio.run(main())
````

### `migrations/script.py.mako`

````mako
"""${message}."""

from alembic import op

revision = ${repr(up_revision)}
down_revision = ${repr(down_revision)}
branch_labels = ${repr(branch_labels)}
depends_on = ${repr(depends_on)}


def upgrade() -> None:
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    ${downgrades if downgrades else "pass"}
````

### `migrations/versions/0001_nucleo_lab.py`

````python
from pathlib import Path

from alembic import op

revision = "0001_nucleo_lab"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # TODO(v0.5): contrastar claves y columnas con el DDL consolidado completo.
    ddl = Path(__file__).with_suffix(".sql").read_text(encoding="utf-8")
    for statement in ddl.split("-- statement\n"):
        if statement.strip():
            op.get_bind().exec_driver_sql(statement)


def downgrade() -> None:
    op.execute("DROP SCHEMA nucleo_lab CASCADE")
````

### `migrations/versions/0001_nucleo_lab.sql`

````sql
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

### `pyproject.toml`

````toml
[project]
name = "contexto-ii-nucleo"
version = "0.5.0"
requires-python = ">=3.12,<3.13"
dependencies = [
    "alembic>=1.14,<2",
    "asyncpg>=0.30,<1",
    "fastapi>=0.115,<1",
    "httpx>=0.28,<1",
    "jsonschema[format-nongpl]>=4.23,<5",
    "pydantic-settings>=2.7,<3",
    "pyyaml>=6.0,<7",
    "sqlalchemy[asyncio]>=2.0,<3",
    "uvicorn>=0.34,<1",
]

[dependency-groups]
dev = [
    "mypy>=1.14,<2",
    "pytest>=8.3,<10",
    "pytest-asyncio>=1,<2",
    "ruff>=0.11,<1",
    "types-jsonschema>=4.23",
    "types-pyyaml>=6.0",
]

[tool.uv]
package = false

[tool.ruff]
target-version = "py312"
line-length = 100

[tool.ruff.lint]
select = ["E4", "E7", "E9", "F", "I", "UP", "B"]

[tool.mypy]
plugins = ["pydantic.mypy"]
python_version = "3.12"
strict = true

[[tool.mypy.overrides]]
module = ["asyncpg", "asyncpg.*"]
ignore_missing_imports = true

[tool.pytest.ini_options]
asyncio_mode = "auto"
asyncio_default_fixture_loop_scope = "function"
testpaths = ["tests"]
addopts = "--strict-config --strict-markers"
````

### `schemas/event-bus.schema.json`

````json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "urn:contexto-ii:event-bus:1.0.0",
  "title": "Contexto II — Contrato de eventos de El Núcleo y Bala",
  "type": "object",
  "properties": {
    "schema_version": { "const": "1.0.0" },
    "event_id": { "type": "string", "format": "uuid" },
    "event_type": {
      "enum": [
        "task.created", "task.assigned", "task.state_changed",
        "attempt.started", "attempt.heartbeat", "action.proposed",
        "action.authorized", "action.rejected", "approval.requested",
        "approval.decided", "action.receipt", "attempt.completed",
        "verification.completed"
      ]
    },
    "occurred_at": { "type": "string", "format": "date-time" },
    "producer_id": { "type": "string", "minLength": 1, "maxLength": 128, "pattern": "^[A-Za-z0-9][A-Za-z0-9._:/-]*$" },
    "producer_role": { "enum": ["core", "agent", "policy", "bala", "verifier", "human_gateway"] },
    "project_id": { "type": "string", "format": "uuid" },
    "mandate_version": { "type": "integer", "minimum": 1 },
    "policy_version": { "type": "integer", "minimum": 1 },
    "correlation_id": { "type": "string", "format": "uuid" },
    "causation_id": { "anyOf": [{ "type": "string", "format": "uuid" }, { "type": "null" }] },
    "trace_id": { "type": "string", "format": "uuid" },
    "task_id": { "anyOf": [{ "type": "string", "format": "uuid" }, { "type": "null" }] },
    "attempt_id": { "anyOf": [{ "type": "string", "format": "uuid" }, { "type": "null" }] },
    "aggregate_type": { "enum": ["task", "attempt", "action", "approval", "verification"] },
    "aggregate_id": { "type": "string", "format": "uuid" },
    "aggregate_version": { "type": "integer", "minimum": 1 },
    "payload": { "type": "object" }
  },
  "required": [
    "schema_version", "event_id", "event_type", "occurred_at",
    "producer_id", "producer_role", "project_id", "mandate_version",
    "policy_version", "correlation_id", "causation_id", "trace_id",
    "task_id", "attempt_id", "aggregate_type", "aggregate_id",
    "aggregate_version", "payload"
  ],
  "additionalProperties": false,
  "$defs": {
    "artifact": {
      "type": "object",
      "properties": {
        "artifact_id": { "type": "string", "format": "uuid" },
        "sha256": { "type": "string", "pattern": "^[a-f0-9]{64}$" },
        "media_type": { "type": "string" },
        "size_bytes": { "type": "integer", "minimum": 0 }
      },
      "required": ["artifact_id", "sha256", "media_type", "size_bytes"],
      "additionalProperties": false
    },
    "money": {
      "type": "object",
      "properties": {
        "currency": { "type": "string", "pattern": "^[A-Z]{3}$" },
        "minor_units": { "type": "integer", "minimum": 0 }
      },
      "required": ["currency", "minor_units"],
      "additionalProperties": false
    }
  },
  "allOf": [
    {
      "if": { "properties": { "event_type": { "const": "task.created" } } },
      "then": {
        "properties": {
          "producer_role": { "enum": ["core"] },
          "aggregate_type": { "const": "task" },
          "task_id": { "type": "string", "format": "uuid" },
          "payload": {
            "type": "object",
            "properties": {
              "objective_id": { "type": "string", "format": "uuid" },
              "spec_ref": { "$ref": "#/$defs/artifact" },
              "deadline": { "type": "string", "format": "date-time" },
              "max_attempts": { "type": "integer", "minimum": 1 },
              "cost_ceiling": { "$ref": "#/$defs/money" },
              "dependency_ids": { "type": "array", "items": { "type": "string", "format": "uuid" } }
            },
            "required": ["objective_id", "spec_ref", "deadline", "max_attempts", "cost_ceiling", "dependency_ids"]
          }
        }
      }
    }
  ]
}
````

### `schemas/intake.lab.schema.json`

````json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "type": "object",
  "required": ["event", "intent"],
  "additionalProperties": false,
  "properties": {
    "event": {"type": "object"},
    "intent": {
      "type": "object",
      "required": ["irreversible", "facts"],
      "additionalProperties": false,
      "properties": {
        "irreversible": {"type": "boolean"},
        "facts": {
          "type": "object",
          "additionalProperties": false,
          "properties": {
            "flujo_recurrente": {"type": "boolean"},
            "flujo_en_mandato": {"type": "boolean"},
            "cambio_material_objetivo": {"type": "boolean"},
            "cambio_material_entregable": {"type": "boolean"},
            "obligacion_externa": {"type": "boolean"},
            "obligacion_preautorizada": {"type": "boolean"},
            "cambio_prioridad_interproyecto": {"type": "boolean"},
            "cancela_proyecto": {"type": "boolean"},
            "suprime_proyecto": {"type": "boolean"},
            "cambia_invariantes": {"type": "boolean"},
            "cambia_identidad": {"type": "boolean"},
            "cambia_seguridad": {"type": "boolean"}
          }
        }
      }
    }
  }
}
````

### `tests/__init__.py`

````python
"""tests."""
````

### `tests/acceptance/__init__.py`

````python
"""tests/acceptance."""
````

### `tests/acceptance/test_critical.py`

````python
from datetime import timedelta
from uuid import UUID, uuid4

import asyncpg
import pytest

from adapters.postgres_execution import Dispatcher, Fenced, PostgresExecution, PostgresPolicy
from core.budget import InsufficientBudget
from core.data import Conflict, Document, canonical, sha256
from core.fsm import State, StateSnapshot
from core.permissions import Permissions, Principal
from core.reservas import ReservaTipo
from interfaces.ports import Effect
from tests.conftest import Lab
from tests.fixtures import create_request, state_event


class BalaDouble:
    def __init__(self, *, lose_response: bool = False, actual: int = 0) -> None:
        self.lose_response = lose_response
        self.actual = actual
        self.sends = 0
        self.reads = 0
        self.ledger: dict[str, Document] = {}

    async def execute(self, effect: Effect) -> Document | None:
        self.sends += 1
        assert effect.effect_key not in self.ledger, "Doble ejecución externa"
        receipt = {
            "status": "CONFIRMED",
            "effect_key": effect.effect_key,
            "payload_hash": effect.payload_hash,
            "cost_minor": self.actual,
        }
        self.ledger[effect.effect_key] = receipt
        return None if self.lose_response else receipt

    async def receipt(self, effect: Effect) -> Document | None:
        self.reads += 1
        return self.ledger.get(effect.effect_key)


async def test_t09_duplicado_atrasado_invalido_y_terminal(lab: Lab) -> None:
    task, request = await lab.task()
    first = state_event(request, State.CREATED, State.READY, 2)

    async def consume(event: Document) -> bool:
        return await lab.store.consume_state_event(event, lab.principal, lab.permissions)

    assert await consume(first)
    assert await consume(first)
    assert await lab.store.get(task) == StateSnapshot(State.READY, 2)
    with pytest.raises(Conflict):
        await consume({**first, "occurred_at": "2026-11-29T00:00:00Z"})
    delayed = state_event(request, State.CREATED, State.READY, 2)
    invalid = state_event(request, State.READY, State.ACCEPTED, 3)
    assert not await consume(delayed)
    assert not await consume(invalid)
    assert not await consume(invalid)
    assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.event_inbox") == 3
    await lab.pools["postgres"].execute(
        "UPDATE nucleo_lab.tasks SET estado='ABANDONED',state_version=3 WHERE task_id=$1", task
    )
    assert not await consume(state_event(request, State.ABANDONED, State.READY, 4))
    assert not await consume(state_event(request, State.READY, State.ASSIGNED, 3))
    assert await lab.store.get(task) == StateSnapshot(State.ABANDONED, 3)


async def test_t10_fence_vencido_y_worker_viejo(lab: Lab) -> None:
    task, _ = await lab.task(State.RUNNING)
    action, payload, _ = await lab.action(task)
    old = await lab.lease(task, "old")
    await lab.expire(old)
    with pytest.raises(Fenced):
        await lab.execution.renew(old, timedelta(minutes=1))
    new = await lab.lease(task, "new")
    assert new.fence == old.fence + 1
    bala = BalaDouble()
    dispatch = Dispatcher(lab.execution, bala)
    with pytest.raises(Fenced):
        await dispatch.dispatch(old, action, payload)
    confirmed = await dispatch.dispatch(new, action, payload)
    assert confirmed is not None and bala.sends == 1
    effect = (await lab.execution.lookup(new, action, payload)).effect
    with pytest.raises(Fenced):
        await lab.execution.settle(old, effect, confirmed)


async def test_t12_acl_rechaza_identidad_falsificada(lab: Lab) -> None:
    request = create_request(lab.project)
    submission = await lab.store.submit(request, ReservaTipo.PROYECTO)
    for claimed in ("human_gateway", "policy"):
        event = {
            **request["event"],
            "event_type": "approval.decided",
            "aggregate_type": "approval",
            "aggregate_id": str(submission.id),
            "producer_id": "agent.lab",
            "producer_role": claimed,
            "payload": {"decision": "APPROVED"},
        }
        lab.bus.validate(event)
        with pytest.raises(PermissionError):
            lab.permissions.require_event(Principal("agent.lab", "agent"), event)
    with pytest.raises(asyncpg.InsufficientPrivilegeError):
        await lab.pools["executor"].execute('SET ROLE "policy"')
    with pytest.raises(asyncpg.InsufficientPrivilegeError):
        await lab.pools["core"].execute(
            """INSERT INTO nucleo_lab.approval_decisions (approval_id,payload_hash,actor,decision)
               VALUES ($1,$2,'humano','APPROVED')""",
            submission.id,
            sha256(canonical(request)),
        )
    with pytest.raises(asyncpg.InsufficientPrivilegeError):
        await lab.pools["executor"].execute("INSERT INTO nucleo_lab.policy_versions VALUES (2)")
    with pytest.raises(asyncpg.InsufficientPrivilegeError):
        await lab.pools["audit"].execute("UPDATE nucleo_lab.mandates SET paused=FALSE")
    assert (
        await lab.pools["core"].fetchval(
            "SELECT estado FROM nucleo_lab.approval_requests WHERE approval_id=$1",
            submission.id,
        )
        == "PENDING"
    )


async def test_t13_pass_sin_criterios_obligatorios(lab: Lab) -> None:
    task, _ = await lab.task(State.VERIFYING)
    state = await lab.store.get(task)
    assert state is not None
    owner = lab.pools["postgres"]
    verifier = lab.pools["verifier"]

    async def report(version: int, evidence: Document) -> None:
        await verifier.execute(
            "INSERT INTO nucleo_lab.verification_runs VALUES ($1,$2,$3,'PASS',$4::jsonb)",
            uuid4(),
            task,
            version,
            canonical(evidence),
        )

    async def accept() -> bool:
        return await lab.store.transition(task, state, State.ACCEPTED, "PASS", "Verificado")

    await report(state.version, {})
    assert not await accept()
    await owner.execute(
        "INSERT INTO nucleo_lab.objective_coverage VALUES ($1,'integridad',TRUE)",
        task,
    )
    await report(state.version, {"integridad": "true"})
    await report(state.version - 1, {"integridad": True})
    assert not await accept()
    assert await lab.store.get(task) == state
    await report(state.version, {"integridad": True})
    assert await accept()
    assert await lab.store.get(task) == StateSnapshot(State.ACCEPTED, state.version + 1)


async def test_t07_doble_gasto_concurrente_200_de_300(lab: Lab) -> None:
    import asyncio

    barrier = asyncio.Barrier(2)

    async def reserve(action: UUID) -> UUID:
        await barrier.wait()
        return await lab.budget.reservar(lab.project, 20_000, action)

    outcomes = await asyncio.gather(reserve(uuid4()), reserve(uuid4()), return_exceptions=True)
    assert sum(isinstance(result, UUID) for result in outcomes) == 1
    assert sum(isinstance(result, InsufficientBudget) for result in outcomes) == 1
    assert (await lab.budget.snapshot(lab.project, None)).available == 10_000
    assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.budget_entries") == 1


async def test_t08_respuesta_perdida_unknown_y_conciliacion(lab: Lab) -> None:
    task, _ = await lab.task(State.RUNNING)
    action, payload, reservation = await lab.action(task, 900)
    assert reservation is not None
    old = await lab.lease(task)
    bala = BalaDouble(lose_response=True, actual=850)
    dispatch = Dispatcher(lab.execution, bala)
    assert await dispatch.dispatch(old, action, payload) is None
    assert await lab.store.block_unknown(task)
    assert await lab.pools["core"].fetchrow(
        "SELECT status,receipt FROM nucleo_lab.effect_receipts WHERE action_id=$1",
        action,
    ) == ("UNKNOWN", None)
    assert (await lab.budget.snapshot(lab.project, task)).exposure == 900
    with pytest.raises(Conflict):
        await lab.budget.liberar(reservation)
    assert await dispatch.dispatch(old, action, payload) is None
    with pytest.raises(Conflict):
        await lab.budget.confirmar(reservation, 850)
    await lab.expire(old)
    await lab.reconnect()
    new = await lab.lease(task, "reconciler", reconcile=True)
    dispatch = Dispatcher(lab.execution, bala)
    receipt = await dispatch.reconcile(new, action, payload)
    assert receipt is not None and receipt["status"] == "CONFIRMED"
    assert await dispatch.reconcile(new, action, payload) == receipt
    assert (bala.sends, bala.reads) == (1, 1)
    budget = await lab.budget.snapshot(lab.project, task)
    assert (budget.exposure, budget.held, budget.confirmed) == (0, 0, 850)
    assert (await lab.store.get(task)) == StateSnapshot(State.BLOCKED, 6)


async def test_t11_cambio_de_politica_invalida_autorizacion(lab: Lab) -> None:
    task, _ = await lab.task(State.RUNNING)
    action, payload, _ = await lab.action(task)
    lease = await lab.lease(task)
    bala = BalaDouble()
    await lab.pools["policy"].execute("INSERT INTO nucleo_lab.policy_versions (version) VALUES (2)")
    with pytest.raises(PermissionError):
        await Dispatcher(lab.execution, bala).dispatch(lease, action, payload)
    reloaded = PostgresExecution(lab.pools["executor"], Permissions(2, lab.permissions.actions))
    with pytest.raises(PermissionError):
        await Dispatcher(reloaded, bala).dispatch(lease, action, payload)
    assert bala.sends == 0
    await PostgresPolicy(lab.pools["policy"]).authorize(action, 2, sha256(canonical(payload)))
    assert await Dispatcher(reloaded, bala).dispatch(lease, action, payload) is not None
    assert bala.sends == 1
````

### `tests/acceptance/test_restart.py`

````python
from uuid import UUID

import asyncpg
import pytest

from adapters.postgres_execution import Dispatcher
from core.fsm import State, StateSnapshot
from core.reservas import ReservaTipo
from tests.acceptance.test_critical import BalaDouble
from tests.conftest import Lab
from tests.fixtures import create_request, state_event


@pytest.mark.parametrize("before_commit", [True, False], ids=["antes_commit", "despues_commit"])
@pytest.mark.parametrize("reservation", [ReservaTipo.NINGUNA, ReservaTipo.PROYECTO])
async def test_t16_reinicio_intake(lab: Lab, before_commit: bool, reservation: ReservaTipo) -> None:
    request = create_request(lab.project)
    task_id = UUID(request["event"]["task_id"])
    if before_commit:
        await lab.inject("event_outbox")
        with pytest.raises(asyncpg.RaiseError, match="fallo de prueba"):
            await lab.store.submit(request, reservation)
        await lab.recover("event_outbox")
        assert await lab.store.get(task_id) is None
        for table in ("artifact_refs", "approval_requests", "event_outbox", "decision_log"):
            assert await lab.pools["core"].fetchval(f"SELECT count(*) FROM nucleo_lab.{table}") == 0
    else:
        await lab.store.submit(request, reservation)  # Se pierde la respuesta al cliente.
    await lab.reconnect()
    result = await lab.store.submit(request, reservation)
    assert result.task_id == task_id
    assert (await lab.store.get(task_id) is not None) == (reservation is ReservaTipo.NINGUNA)
    assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.event_outbox") == 1
    assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.decision_log") == 1
    assert await lab.pools["core"].fetchval(
        "SELECT count(*) FROM nucleo_lab.approval_requests"
    ) == (reservation is ReservaTipo.PROYECTO)


@pytest.mark.parametrize("before_commit", [True, False], ids=["antes_commit", "despues_commit"])
async def test_t16_reinicio_inbox_y_cas(lab: Lab, before_commit: bool) -> None:
    task, request = await lab.task()
    event = state_event(request, State.CREATED, State.READY, 2)
    if before_commit:
        await lab.inject("event_inbox")
        with pytest.raises(asyncpg.RaiseError, match="fallo de prueba"):
            await lab.store.consume_state_event(event, lab.principal, lab.permissions)
        await lab.recover("event_inbox")
        assert await lab.store.get(task) == StateSnapshot(State.CREATED, 1)
    else:
        await lab.store.consume_state_event(event, lab.principal, lab.permissions)
    await lab.reconnect()
    assert await lab.store.consume_state_event(event, lab.principal, lab.permissions)
    assert await lab.store.get(task) == StateSnapshot(State.READY, 2)
    assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.event_inbox") == 1


@pytest.mark.parametrize("before_commit", [True, False], ids=["antes_commit", "despues_commit"])
async def test_t16_reinicio_claim_y_exposicion(lab: Lab, before_commit: bool) -> None:
    task, _ = await lab.task(State.RUNNING)
    action, payload, _ = await lab.action(task, 100)
    lease = await lab.lease(task)
    if before_commit:
        await lab.inject("effect_receipts")
        with pytest.raises(asyncpg.RaiseError, match="fallo de prueba"):
            await lab.execution.claim(lease, action, payload)
        await lab.recover("effect_receipts")
    else:
        assert (await lab.execution.claim(lease, action, payload)).created
    await lab.reconnect()
    budget = await lab.budget.snapshot(lab.project, task)
    assert (budget.held, budget.exposure) == ((100, 0) if before_commit else (0, 100))
    bala = BalaDouble()
    dispatch = Dispatcher(lab.execution, bala)
    found = await dispatch.dispatch(lease, action, payload)
    if before_commit:
        assert found is not None and bala.sends == 1
    else:
        assert found is None and bala.sends == 0
        assert await dispatch.reconcile(lease, action, payload) is None


@pytest.mark.parametrize("before_commit", [True, False], ids=["antes_commit", "despues_commit"])
async def test_t16_reinicio_recibo_y_confirmacion(lab: Lab, before_commit: bool) -> None:
    task, _ = await lab.task(State.RUNNING)
    action, payload, _ = await lab.action(task, 100)
    lease = await lab.lease(task)
    bala = BalaDouble(actual=50)
    dispatch = Dispatcher(lab.execution, bala)
    if before_commit:
        await lab.inject("effect_receipts", "UPDATE")
        with pytest.raises(asyncpg.RaiseError, match="fallo de prueba"):
            await dispatch.dispatch(lease, action, payload)
        await lab.recover("effect_receipts")
        previous = await lab.budget.snapshot(lab.project, task)
        assert (previous.exposure, previous.confirmed) == (100, 0)
    else:
        assert await dispatch.dispatch(lease, action, payload) is not None
    await lab.reconnect()
    dispatch = Dispatcher(lab.execution, bala)
    assert await dispatch.reconcile(lease, action, payload) is not None
    assert bala.sends == 1 and bala.reads == int(before_commit)
    budget = await lab.budget.snapshot(lab.project, task)
    assert (budget.held, budget.exposure, budget.confirmed) == (0, 0, 50)


@pytest.mark.parametrize("before_commit", [True, False], ids=["antes_commit", "despues_commit"])
@pytest.mark.parametrize("operation", ["reservar", "confirmar", "liberar"])
async def test_t16_reinicio_presupuesto(lab: Lab, before_commit: bool, operation: str) -> None:
    from uuid import uuid4

    task, _ = await lab.task()
    action = uuid4()
    reservation = None
    if operation != "reservar":
        reservation = await lab.budget.reservar(lab.project, 100, action, task_id=task)

    async def write() -> UUID | None:
        if operation == "reservar":
            return await lab.budget.reservar(lab.project, 100, action, task_id=task)
        assert reservation is not None
        if operation == "confirmar":
            await lab.budget.confirmar(reservation, 80)
        else:
            await lab.budget.liberar(reservation)
        return None

    original = None
    if before_commit:
        # En reserva, el asiento se inserta antes de incrementar la retención.
        # En confirmación y liberación, los contadores cambian antes del asiento.
        table = "budget_accounts" if operation == "reservar" else "budget_entries"
        await lab.inject(table, "UPDATE")
        with pytest.raises(asyncpg.RaiseError, match="fallo de prueba"):
            await write()
        await lab.recover(table)
        budget = await lab.budget.snapshot(lab.project, task)
        assert budget.confirmed == 0 and budget.held == (0 if operation == "reservar" else 100)
    else:
        original = await write()
    await lab.reconnect()
    result = await write()
    if original is not None:
        assert result == original
    budget = await lab.budget.snapshot(lab.project, task)
    assert budget.held == (100 if operation == "reservar" else 0)
    assert budget.confirmed == (80 if operation == "confirmar" else 0)
    assert await lab.pools["core"].fetchval("SELECT count(*) FROM nucleo_lab.budget_entries") == 1
````

### `tests/conftest.py`

````python
from __future__ import annotations

import asyncio
import os
import sys
from collections.abc import AsyncIterator
from datetime import timedelta
from pathlib import Path
from uuid import UUID, uuid4

import asyncpg
import pytest_asyncio

from adapters.postgres_budget import PostgresBudget
from adapters.postgres_execution import Lease, PostgresExecution, PostgresPolicy
from adapters.postgres_store import PostgresStore
from config.lab import LAB_TRANSITIONS
from config.policy import load_permissions
from config.secrets import ROLES
from config.settings import Settings
from core.data import Document, canonical, sha256
from core.fsm import State
from core.permissions import Principal
from core.reservas import ReservaTipo
from main import SCHEMAS
from tests.fixtures import create_request
from validators.schema import Schema202012


class Lab:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.pools: dict[str, asyncpg.Pool] = {}
        self.project = uuid4()
        self.permissions = load_permissions(Path("config/permissions.yaml"))
        self.principal = Principal(settings.producer_id, "core")
        self.bus = Schema202012(SCHEMAS / "event-bus.schema.json")

    async def connect(self) -> None:
        for name in ("postgres", *ROLES):
            self.pools[name] = await asyncpg.create_pool(
                self.settings.pg_url(name),
                min_size=1,
                max_size=5,
            )
            assert await self.pools[name].fetchval("SELECT current_user") == name

    async def close(self) -> None:
        await asyncio.gather(*(pool.close() for pool in self.pools.values()))
        self.pools.clear()

    async def reconnect(self) -> None:
        await self.close()
        await self.connect()

    @property
    def store(self) -> PostgresStore:
        return PostgresStore(self.pools["core"], LAB_TRANSITIONS, self.bus)

    @property
    def budget(self) -> PostgresBudget:
        return PostgresBudget(self.pools["core"])

    @property
    def execution(self) -> PostgresExecution:
        return PostgresExecution(self.pools["executor"], self.permissions)

    async def seed(self) -> None:
        await self.pools["postgres"].execute(
            "INSERT INTO nucleo_lab.projects VALUES ($1,'Lab','Pruebas','active',300,50)",
            self.project,
        )

    async def task(self, target: State = State.CREATED) -> tuple[UUID, Document]:
        request = create_request(self.project)
        self.bus.validate(request["event"])
        added = await self.store.submit(request, ReservaTipo.NINGUNA)
        path = (State.CREATED, State.READY, State.ASSIGNED, State.RUNNING, State.VERIFYING)
        for new in path[1 : path.index(target) + 1]:
            prior = await self.store.get(added.task_id)
            assert prior is not None
            assert await self.store.transition(added.task_id, prior, new, "LAB", "Preparación")
        return added.task_id, request

    async def action(self, task: UUID, cost: int = 0) -> tuple[UUID, Document, UUID | None]:
        action_id, effect_key = uuid4(), str(uuid4())
        payload = {"message": "registro local"}
        digest = sha256(canonical(payload))
        await self.pools["core"].execute(
            """INSERT INTO nucleo_lab.actions
               (action_id,task_id,capability,effect_key,cost_ceiling,payload_hash)
               VALUES ($1,$2,'lab.record',$3,$4,$5)""",
            action_id,
            task,
            effect_key,
            cost,
            digest,
        )
        await PostgresPolicy(self.pools["policy"]).authorize(action_id, 1, digest)
        reservation = (
            await self.budget.reservar(self.project, cost, action_id, task_id=task)
            if (cost)
            else None
        )
        return action_id, payload, reservation

    async def lease(self, task: UUID, worker: str = "worker", *, reconcile: bool = False) -> Lease:
        return await self.execution.acquire(task, worker, timedelta(minutes=1), reconcile=reconcile)

    async def expire(self, lease: Lease) -> None:
        await self.pools["postgres"].execute(
            """UPDATE nucleo_lab.task_attempts SET lease_until=clock_timestamp()-interval '1 second'
               WHERE task_id=$1 AND fence=$2""",
            lease.task_id,
            lease.fence,
        )

    async def inject(self, table: str, operation: str = "INSERT") -> None:
        await self.pools["postgres"].execute(f"""
            CREATE FUNCTION nucleo_lab.inject_fault() RETURNS trigger LANGUAGE plpgsql AS $$
            BEGIN RAISE EXCEPTION 'fallo de prueba'; END;
            $$;
            CREATE TRIGGER test_fault BEFORE {operation} ON nucleo_lab.{table}
            FOR EACH ROW EXECUTE FUNCTION nucleo_lab.inject_fault();
        """)

    async def recover(self, table: str) -> None:
        await self.pools["postgres"].execute(f"""
            DROP TRIGGER test_fault ON nucleo_lab.{table};
            DROP FUNCTION nucleo_lab.inject_fault();
        """)


@pytest_asyncio.fixture
async def lab() -> AsyncIterator[Lab]:
    base = Settings()
    name = f"nucleo_test_{uuid4().hex}"
    admin = await asyncpg.connect(base.pg_url("postgres"))
    try:
        await admin.execute(f'CREATE DATABASE "{name}"')
        settings = base.model_copy(update={"pg_database": name})
        environment = {**os.environ, "NUCLEO_PG_DATABASE": name}
        fixture = Lab(settings)
        try:
            proc = await asyncio.create_subprocess_exec(
                sys.executable,
                "-m",
                "alembic",
                "upgrade",
                "head",
                env=environment,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await proc.communicate()
            assert proc.returncode == 0, stderr.decode()
            await fixture.connect()
            await fixture.seed()
            yield fixture
        finally:
            await fixture.close()
            await admin.execute(f'DROP DATABASE "{name}" WITH (FORCE)')
    finally:
        await admin.close()
````

### `tests/fixtures.py`

````python
from copy import deepcopy
from datetime import UTC, datetime, timedelta
from typing import cast
from uuid import UUID, uuid4

from core.data import Document
from core.fsm import State


def create_request(project_id: UUID, cents: int = 0) -> Document:
    now = datetime.now(UTC)
    task_id = str(uuid4())
    return {
        "event": {
            "schema_version": "1.0.0",
            "event_id": str(uuid4()),
            "event_type": "task.created",
            "occurred_at": now.isoformat(),
            "producer_id": "nucleo.lab",
            "producer_role": "core",
            "project_id": str(project_id),
            "mandate_version": 1,
            "policy_version": 1,
            "correlation_id": str(uuid4()),
            "causation_id": None,
            "trace_id": str(uuid4()),
            "task_id": task_id,
            "attempt_id": None,
            "aggregate_type": "task",
            "aggregate_id": task_id,
            "aggregate_version": 1,
            "payload": {
                "objective_id": str(uuid4()),
                "spec_ref": {
                    "artifact_id": str(uuid4()),
                    "sha256": "a" * 64,
                    "media_type": "text/plain",
                    "size_bytes": 1,
                },
                "deadline": (now + timedelta(days=1)).isoformat(),
                "max_attempts": 1,
                "cost_ceiling": {"currency": "MXN", "minor_units": cents},
                "dependency_ids": [],
            },
        },
        "intent": {"irreversible": False, "facts": {}},
    }


def state_event(request: Document, from_state: State, to_state: State, version: int) -> Document:
    event = deepcopy(cast(Document, request["event"]))
    event.update(
        event_id=str(uuid4()),
        event_type="task.state_changed",
        aggregate_version=version,
        payload={
            "from_state": from_state.value,
            "to_state": to_state.value,
            "reason_code": "LAB",
            "reason": "Movimiento de laboratorio",
        },
    )
    return event
````

### `tests/integration/__init__.py`

````python
"""tests/integration."""
````

### `tests/integration/test_api.py`

````python
from uuid import UUID

import httpx

from core.fsm import State, StateSnapshot
from main import configure_app
from tests.conftest import Lab
from tests.fixtures import create_request


async def test_intake_y_admin_con_postgres(lab: Lab) -> None:
    app = configure_app(lab.pools["core"], lab.settings)
    intake = {"Authorization": "Bearer " + lab.settings.secret("intake")}
    admin = {"Authorization": "Bearer " + lab.settings.secret("admin")}
    body = create_request(lab.project)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as http:
        assert (await http.post("/tareas", json=body)).status_code == 401
        assert (await http.post("/tareas", json={"bad": True}, headers=intake)).status_code == 422
        bad = create_request(lab.project)
        bad["event"]["trace_id"] = "no-es-uuid"
        assert (await http.post("/tareas", json=bad, headers=intake)).status_code == 422
        created = await http.post("/tareas", json=body, headers=intake)
        assert created.status_code == 201, created.text
        task = UUID(created.json()["task_id"])
        assert await lab.store.get(task) == StateSnapshot(State.CREATED, 1)
        again = await http.post("/tareas", json=body, headers=intake)
        assert again.status_code == 201 and created.json() == again.json()

        for reservation, request, hours in (
            ("PROYECTO", create_request(lab.project), 72),
            ("PRESUPUESTO", create_request(lab.project, 5_001), 24),
        ):
            if reservation == "PROYECTO":
                request["intent"]["facts"] = {"cancela_proyecto": True}
            response = await http.post("/tareas", json=request, headers=intake)
            assert response.status_code == 202 and response.json()["reservation"] == reservation
            assert await lab.store.get(UUID(response.json()["task_id"])) is None
            approval = UUID(response.json()["id"])
            row = await lab.pools["core"].fetchrow(
                """SELECT estado, extract(epoch from expires_at-clock_timestamp())/3600 AS hours
                   FROM nucleo_lab.approval_requests WHERE approval_id=$1""",
                approval,
            )
            assert row["estado"] == "PENDING" and hours - 0.01 < float(row["hours"]) <= hours
            assert (
                await http.post("/tareas", json=request, headers=intake)
            ).json() == response.json()
            request["intent"]["irreversible"] = True
            assert (await http.post("/tareas", json=request, headers=intake)).status_code == 409

        assert (
            await http.post("/admin/kill-switch", json={"paused": True}, headers=intake)
        ).status_code == 401
        paused = await http.post("/admin/kill-switch", json={"paused": True}, headers=admin)
        assert paused.json() == {"paused": True, "blocked_tasks": 1}
        assert await lab.store.get(task) == StateSnapshot(State.BLOCKED, 2)
        assert (
            await http.post("/tareas", json=create_request(lab.project), headers=intake)
        ).status_code == 409
        status = await http.get("/admin/digest", headers=admin)
        assert status.status_code == 200 and status.json()["valid"] is True
        checkpoint = await http.post("/admin/checkpoint", headers=admin)
        assert checkpoint.status_code == 202
        assert checkpoint.json()["witnesses"] == {"git": False, "gist": False}
````

### `tests/integration/test_postgres.py`

````python
import asyncio
from dataclasses import dataclass
from uuid import uuid4

import asyncpg
import pytest

from adapters.checkpoints import Checkpoints
from adapters.postgres_log import PostgresDecisionLog
from core.budget import InsufficientBudget
from core.data import Conflict
from core.fsm import State, StateSnapshot
from interfaces.ports import Head
from tests.conftest import Lab


async def test_hash_chain_diez_entradas_y_deteccion_de_alteracion(lab: Lab) -> None:
    owner = lab.pools["postgres"]
    log = PostgresDecisionLog(lab.pools["core"])
    hashes = await asyncio.gather(
        *(log.registrar({"action": "test", "number": n}) for n in range(10))
    )
    assert len(set(hashes)) == 10
    head = await log.head()
    assert head.seq == 10
    assert await log.verificar_cadena(head)
    for sql in (
        "UPDATE nucleo_lab.decision_log SET event_text='{}'",
        "DELETE FROM nucleo_lab.decision_log",
        "TRUNCATE nucleo_lab.decision_log",
    ):
        with pytest.raises(asyncpg.ObjectNotInPrerequisiteStateError, match="append-only"):
            await owner.execute(sql + (" CASCADE" if sql.startswith("TRUNCATE") else ""))
    async with owner.acquire() as conn, conn.transaction():
        await conn.execute(
            "ALTER TABLE nucleo_lab.decision_log DISABLE TRIGGER decision_log_append_only"
        )
        await conn.execute("UPDATE nucleo_lab.decision_log SET event_text='{}' WHERE log_seq=5")
        await conn.execute(
            "ALTER TABLE nucleo_lab.decision_log ENABLE ALWAYS TRIGGER decision_log_append_only"
        )
    assert not await log.verificar_cadena(head)


async def test_estado_sql_y_compare_and_swap(lab: Lab) -> None:
    task, _ = await lab.task()
    for state in State:
        await lab.pools["postgres"].execute(
            "UPDATE nucleo_lab.tasks SET estado=$2 WHERE task_id=$1",
            task,
            state.value,
        )
    with pytest.raises(asyncpg.CheckViolationError):
        await lab.pools["postgres"].execute(
            "UPDATE nucleo_lab.tasks SET estado='pendiente' WHERE task_id=$1",
            task,
        )
    await lab.pools["postgres"].execute(
        "UPDATE nucleo_lab.tasks SET estado='CREATED' WHERE task_id=$1",
        task,
    )
    start = StateSnapshot(State.CREATED, 1)
    results = await asyncio.gather(
        *(lab.store.transition(task, start, State.READY, "LAB", "Transición") for _ in range(2))
    )
    assert sorted(results) == [False, True]
    assert await lab.store.get(task) == StateSnapshot(State.READY, 2)
    await lab.pools["postgres"].execute(
        "UPDATE nucleo_lab.tasks SET estado='CREATED',state_version=3 WHERE task_id=$1",
        task,
    )
    assert not await lab.store.transition(task, start, State.READY, "LAB", "Snapshot obsoleto")


async def test_presupuesto_cuenta_tope_tarea_e_idempotencia(lab: Lab) -> None:
    task, _ = await lab.task()
    first = uuid4()
    one = await lab.budget.reservar(lab.project, 4_000, first, task_id=task)
    assert await lab.budget.reservar(lab.project, 4_000, first, task_id=task) == one
    with pytest.raises(Conflict):
        await lab.budget.reservar(lab.project, 4_001, first, task_id=task)
    with pytest.raises(InsufficientBudget):
        await lab.budget.reservar(lab.project, 1_001, uuid4(), task_id=task)
    with pytest.raises(InsufficientBudget):
        await lab.budget.confirmar(one, 4_001)
    await lab.budget.confirmar(one, 3_000)
    await lab.budget.confirmar(one, 3_000)
    two = await lab.budget.reservar(lab.project, 2_000, uuid4(), task_id=task)
    await lab.budget.liberar(two)
    await lab.budget.liberar(two)
    budget = await lab.budget.snapshot(lab.project, task)
    assert (budget.available, budget.held, budget.confirmed, budget.task_committed) == (
        27_000,
        0,
        3_000,
        3_000,
    )


@dataclass
class Witness:
    calls: int = 0
    fail_once: bool = False

    async def put(self, head: Head) -> None:
        self.calls += 1
        if self.fail_once and self.calls == 1:
            raise OSError("temporal")


async def test_checkpoint_doble_reintenta_solo_el_testigo_pendiente(lab: Lab) -> None:
    core = Checkpoints(lab.pools["core"])
    audit = Checkpoints(lab.pools["audit"])
    await core.log.registrar({"example": True})
    head = await core.request()
    assert head is not None
    git, gist = Witness(), Witness(fail_once=True)
    assert await audit.replicate(git, gist) == {head.seq: {"git": True, "gist": False}}
    assert await core.status(head) == {"git": True, "gist": False}
    assert await audit.replicate(git, gist) == {head.seq: {"git": True, "gist": True}}
    assert await core.status(head) == {"git": True, "gist": True}
    assert (git.calls, gist.calls) == (1, 2)
````

### `tests/unit/__init__.py`

````python
"""tests/unit."""
````

### `tests/unit/test_adapters.py`

````python
import asyncio
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

import httpx
import pytest

from adapters.bala_http import BalaHTTP
from adapters.checkpoints import GistWitness, GitWitness, anchor_file
from adapters.llm_router import LLMRouter
from interfaces.ports import Effect, Head


async def test_bala_post_unico_y_get_reintenta() -> None:
    seen: list[str] = []
    effect = Effect(uuid4(), "laboratorio/uno", 3, 2, {}, "f" * 64)

    def route(request: httpx.Request) -> httpx.Response:
        seen.append(request.method)
        if request.method == "POST":
            assert request.headers["Idempotency-Key"] == effect.effect_key
            raise httpx.ReadTimeout("recepción incierta", request=request)
        assert "laboratorio%2Funo" in str(request.url)
        if len(seen) == 2:
            return httpx.Response(503)
        return httpx.Response(200, json={"status": "CONFIRMED"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(route), base_url="http://test") as c:
        bala = BalaHTTP(c, "/lab/execute", "/lab/receipts/{effect_key}")
        assert await bala.execute(effect) is None
        assert await bala.receipt(effect) == {"status": "CONFIRMED"}
    assert seen == ["POST", "GET", "GET"]


@dataclass
class Model:
    answer: Callable[[], Awaitable[str]]

    async def generate(self, prompt: str) -> str:
        return await self.answer()


async def test_llm_escalamiento_especulativo() -> None:
    cancelled = asyncio.Event()

    async def slow() -> str:
        try:
            await asyncio.Event().wait()
        finally:
            cancelled.set()
        return "a"

    async def quick() -> str:
        return "b"

    router = LLMRouter((Model(slow), Model(quick), Model(quick)), str.isalpha, speculate_after=0.01)
    assert await asyncio.wait_for(router.generate("p"), 1) == "b"
    assert cancelled.is_set()


async def test_anclajes_git_local_y_gist_simulado(tmp_path: Path) -> None:
    repo, clone = tmp_path / "origin.git", tmp_path / "clone"
    head = Head(1, "a" * 64)
    name, body = anchor_file(head)
    clone.mkdir()
    git = GitWitness(clone)
    await git._git("init", "-b", "main")
    await git._git("config", "user.email", "lab@localhost")
    await git._git("config", "user.name", "Lab")
    await git._git("init", "--bare", str(repo))
    await git._git("remote", "add", "origin", str(repo))
    await git.put(head)
    await git.put(head)
    assert await git._git("show", "origin/main:" + name) == body
    assert (await git._git("rev-list", "--count", "origin/main")).strip() == "1"

    state: dict[str, dict[str, str]] = {}
    calls: list[str] = []

    def route(request: httpx.Request) -> httpx.Response:
        calls.append(request.method)
        if request.method == "PATCH":
            state[name] = {"content": body}
            assert request.url.path == "/gists/abc"
            assert name.encode() in request.content
        return httpx.Response(200, json={"public": True, "files": state})

    async with httpx.AsyncClient(
        transport=httpx.MockTransport(route), base_url="https://test"
    ) as c:
        gist = GistWitness(c, "abc")
        await gist.put(head)
        await gist.put(head)
    assert calls == ["GET", "PATCH", "GET"]


def test_cantidad_de_tiers() -> None:
    with pytest.raises(ValueError, match="demora"):

        async def quick() -> str:
            return "b"

        m = Model(quick)
        LLMRouter((m, m, m), str.isalpha, speculate_after=0)
````

### `tests/unit/test_fsm.py`

````python
from uuid import uuid4

import pytest

from config.lab import LAB_TRANSITIONS
from core.fsm import State, StateSnapshot, transition


def test_transicion_valida() -> None:
    task = uuid4()
    snapshot = StateSnapshot(State.CREATED, 3)
    result = transition(
        task, snapshot, State.READY, "OK", "Requisitos satisfechos", allowed=LAB_TRANSITIONS
    )
    assert result is not None
    assert (result.task_id, result.current, result.target) == (task, snapshot, State.READY)


def test_transicion_invalida() -> None:
    task = uuid4()
    origin = StateSnapshot(State.CREATED, 1)
    assert transition(task, origin, State.RUNNING, "INVALID", "", allowed=LAB_TRANSITIONS) is None
    assert transition(task, origin, State.READY, "PENDIENTE_MATRIZ", "") is None


@pytest.mark.parametrize("terminal", [State.ACCEPTED, State.ABANDONED])
def test_terminal_rechazada_aun_si_hay_arista(terminal: State) -> None:
    assert (
        transition(
            uuid4(),
            StateSnapshot(terminal, 1),
            State.CREATED,
            "LATE",
            "",
            allowed={terminal: frozenset({State.CREATED})},
        )
        is None
    )
````

### `tests/unit/test_orchestrator.py`

````python
from dataclasses import replace
from uuid import UUID, uuid4

from core.budget import Budget
from core.data import Document
from core.orchestrator import Orchestrator
from core.reservas import HechosDecision, IntentoDecision, ReservaTipo
from interfaces.ports import Head, Plan, Work


class Doubles:
    def __init__(self, work: Work, plan: Plan) -> None:
        self.work, self.plan = work, plan
        self.steps: list[str] = []
        self.logged: list[Document] = []

    async def perceive(self) -> Work:
        return self.work

    async def generate(self, prompt: str) -> str:
        self.steps.append("llm")
        return prompt

    async def interpret(self, work: Work, output: str) -> Plan:
        return self.plan

    async def request_approval(self, intent: IntentoDecision, kind: ReservaTipo) -> None:
        self.steps.append(f"approval:{kind}")

    async def act(self, intent: IntentoDecision) -> Document:
        self.steps.append("act")
        return {"status": "CONFIRMED"}

    async def snapshot(self, project_id: UUID, task_id: UUID | None) -> Budget:
        return Budget(30_000, 0, 0, 0)

    async def reservar(
        self,
        project_id: UUID,
        monto: int,
        action_id: UUID,
        *,
        task_id: UUID | None = None,
    ) -> UUID:
        raise AssertionError("La orquestación usa el puerto de acción")

    async def confirmar(self, reservation_id: UUID, costo_real: int) -> None:
        raise AssertionError("La orquestación usa el puerto de acción")

    async def liberar(self, reservation_id: UUID) -> None:
        raise AssertionError("La orquestación usa el puerto de acción")

    async def registrar(self, evento: Document) -> str:
        self.logged.append(evento)
        return "0" * 64

    async def verificar_cadena(self, checkpoint: Head | None = None) -> bool:
        return True

    async def head(self) -> Head:
        return Head(len(self.logged), "0" * 64)


async def test_c1_c2_c3_en_el_bucle() -> None:
    base = IntentoDecision(uuid4(), uuid4(), 0, HechosDecision())
    high = replace(base, costo_centavos=2_000)
    irreversible = replace(base, irreversible=True)
    doubles = Doubles(Work("p", base), Plan(high, (irreversible,)))
    assert await Orchestrator(doubles, doubles, doubles, doubles).run_once()
    assert doubles.steps == ["llm", "act"]
    assert [item["stage"] for item in doubles.logged[:3]] == ["PRE_LLM", "POST_PLAN", "PRE_ACCION"]

    needs_approval = replace(base, hechos=HechosDecision(cancela_proyecto=True))
    for work, plan, stages in (
        (Work("p", needs_approval), Plan(base, ()), ["approval:PROYECTO"]),
        (
            Work("p", base),
            Plan(replace(needs_approval, costo_centavos=1_001), ()),
            ["llm", "approval:PROYECTO"],
        ),
        (
            Work("p", base),
            Plan(base, (replace(needs_approval, irreversible=True),)),
            ["llm", "approval:PROYECTO"],
        ),
    ):
        doubles = Doubles(work, plan)
        assert await Orchestrator(doubles, doubles, doubles, doubles).run_once()
        assert doubles.steps == stages
````

### `tests/unit/test_reservas.py`

````python
import ast
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import pytest

from core.budget import Budget
from core.reservas import (
    Etapa,
    HechosDecision,
    IntentoDecision,
    ReservaTipo,
    aplica,
    evaluar,
    p1,
    p2,
    p3,
    p4,
    p5,
    p6,
)


@pytest.mark.parametrize(
    ("predicate", "reserva", "autonomo"),
    [
        (
            p1,
            HechosDecision(flujo_recurrente=True),
            HechosDecision(flujo_recurrente=True, flujo_en_mandato=True),
        ),
        (p2, HechosDecision(cambio_material_entregable=True), HechosDecision()),
        (
            p3,
            HechosDecision(obligacion_externa=True),
            HechosDecision(obligacion_externa=True, obligacion_preautorizada=True),
        ),
        (p4, HechosDecision(cambio_prioridad_interproyecto=True), HechosDecision()),
        (p5, HechosDecision(suprime_proyecto=True), HechosDecision()),
        (p6, HechosDecision(cambia_seguridad=True), HechosDecision()),
    ],
)
def test_p1_p6(
    predicate: Callable[[HechosDecision], bool],
    reserva: HechosDecision,
    autonomo: HechosDecision,
) -> None:
    assert predicate(reserva) and not predicate(autonomo)
    intent = IntentoDecision(uuid4(), uuid4(), 0, reserva)
    assert evaluar(intent, Etapa.PRE_LLM) is ReservaTipo.PROYECTO
    assert evaluar(replace(intent, hechos=autonomo), Etapa.PRE_LLM) is ReservaTipo.NINGUNA


def test_etapas_y_presupuesto() -> None:
    budget = Budget(30_000, 1_000, 2_000, 5_000, task_committed=4_000, project_exposure=2_000)
    intent = IntentoDecision(uuid4(), uuid4(), 1_000, HechosDecision(), presupuesto=budget)
    assert budget.available == 22_000
    assert evaluar(intent, Etapa.PRE_LLM) is ReservaTipo.NINGUNA
    assert not aplica(intent, Etapa.POST_PLAN)
    assert aplica(replace(intent, costo_centavos=1_001), Etapa.POST_PLAN)
    assert (
        evaluar(replace(intent, costo_centavos=1_001), Etapa.POST_PLAN) is ReservaTipo.PRESUPUESTO
    )
    assert not aplica(replace(intent, costo_centavos=10_000), Etapa.PRE_ACCION)
    assert aplica(replace(intent, costo_centavos=10_001), Etapa.PRE_ACCION)
    assert aplica(replace(intent, irreversible=True), Etapa.PRE_ACCION)
    assert evaluar(replace(intent, presupuesto=None), Etapa.PRE_LLM) is ReservaTipo.PRESUPUESTO


def test_reservas_sin_dependencia_de_adapters() -> None:
    tree = ast.parse(Path("core/reservas.py").read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all("adapters" not in alias.name.split(".") for alias in node.names)
        if isinstance(node, ast.ImportFrom):
            assert "adapters" not in (node.module or "").split(".")
            assert all(alias.name != "llm_router" for alias in node.names)
        if isinstance(node, ast.Call):
            assert not (isinstance(node.func, ast.Name) and node.func.id == "__import__")
            assert not (isinstance(node.func, ast.Attribute) and node.func.attr == "import_module")
````

### `uv.lock`

````toml
version = 1
revision = 5
requires-python = "==3.12.*"

[[package]]
name = "alembic"
version = "1.20.1"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "mako" },
    { name = "sqlalchemy" },
    { name = "typing-extensions" },
]
sdist = { url = "https://files.pythonhosted.org/packages/93/1c/00909e0fbebad2121d916fdcab044cae988146680e9ee4387ba25fef8747/alembic-1.20.1.tar.gz", hash = "sha256:83490def1f723413db5096591f7609ac52544805be93849170088ed04f5a2e0b", size = 2103576, upload-time = "2026-10-22T03:24:35.93Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/11/3c/8740f5b4e1bd57333e4f84265b9b6363da4f7cf70f5622dd1e2fde7a0bd5/alembic-1.20.1-py3-none-any.whl", hash = "sha256:9970712cfb81ea26c8658d378aaa5b8f6ff9146e5bb111d70497c164016cf598", size = 270355, upload-time = "2026-10-22T03:24:37.667Z" },
]

[[package]]
name = "annotated-doc"
version = "0.0.7"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/0b/7d/bdbf3062e5dae31da8b3de1e3269110beb93d268df4a7f6d22b167c6cee0/annotated_doc-0.0.7.tar.gz", hash = "sha256:0a30ef8f5322a4173720ae6712dc9a5e58f5a19868f3f167b4b5778db066c2b5", size = 10764, upload-time = "2026-11-18T11:06:55.181Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/5e/b1/9530d6bee606979d54501adcc767d958a38929827f11a524b0d93429d2ad/annotated_doc-0.0.7-py3-none-any.whl", hash = "sha256:6bc31bbbec6dfaaedc1676dbc11dbda96fe22a2b5c400e9ebad113fec44a9dc6", size = 5286, upload-time = "2026-11-18T11:06:54.096Z" },
]

[[package]]
name = "annotated-types"
version = "0.8.0"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/5f/56/a8120250d128bed162cd73c76d45f6ef9991f3e068f62a8ee060afa3104a/annotated_types-0.8.0.tar.gz", hash = "sha256:13b2beaad985e05e2d6407ee4c4f35590b11f8d693a258a561055cac8f64cab7", size = 15893, upload-time = "2026-07-23T20:16:13.995Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/99/91/8acff4f5e50511b911bbccb72b8628a49c68ce14148cd9f6431094859a90/annotated_types-0.8.0-py3-none-any.whl", hash = "sha256:f072f4d804ea359e4eaf198b1af7a8b0943881a87f31bb764f8bf219bb9419e0", size = 13427, upload-time = "2026-07-23T20:16:12.938Z" },
]

[[package]]
name = "anyio"
version = "4.16.0"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "idna" },
    { name = "typing-extensions" },
]
sdist = { url = "https://files.pythonhosted.org/packages/a1/98/7e457a3b014976887a050561955c0b76e1e7e2d6e27b78ecef2ef80518f2/anyio-4.16.0.tar.gz", hash = "sha256:59bb03251907983d1603d27c3087ddb1e93299ea2163adcdba37899a4fb12ffb", size = 310971, upload-time = "2026-11-01T11:20:07.282Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/a9/16/7757fb84c819accc7d7e9af5291b261e4abb8627ee040f99e7d35ef2457a/anyio-4.16.0-py3-none-any.whl", hash = "sha256:c66ae634e0b8228396b801741beb3294326d4b6102f7bba4041c0dfb58c29026", size = 134521, upload-time = "2026-11-01T11:20:05.59Z" },
]

[[package]]
name = "arrow"
version = "1.4.0"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "python-dateutil" },
    { name = "tzdata" },
]
sdist = { url = "https://files.pythonhosted.org/packages/b9/33/032cdc44182491aa708d06a68b62434140d8c50820a087fac7af37703357/arrow-1.4.0.tar.gz", hash = "sha256:ed0cc050e98001b8779e84d461b0098c4ac597e88704a655582b21d116e526d7", size = 152931, upload-time = "2025-10-18T17:46:46.761Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/ed/c9/d7977eaacb9df673210491da99e6a247e93df98c715fc43fd136ce1d3d33/arrow-1.4.0-py3-none-any.whl", hash = "sha256:749f0769958ebdc79c173ff0b0670d59051a535fa26e8eba02953dc19eb43205", size = 68797, upload-time = "2025-10-18T17:46:45.663Z" },
]

[[package]]
name = "asyncpg"
version = "0.32.0"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/80/4e/59dc964f962f09e3ed472e5d2d3ba670a41a2be25080dc62ab3db507ff5e/asyncpg-0.32.0.tar.gz", hash = "sha256:45e64e56714d888330b884aad1dfb363d0bf43fb343e3d1a8968525f3bade478", size = 1075156, upload-time = "2026-10-06T20:32:40.251Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/73/06/d5f956db9c936c90cd3289cf948a86c3efc9849e26354356c23da29f6a2d/asyncpg-0.32.0-cp312-cp312-macosx_11_0_arm64.whl", hash = "sha256:7cb31f7a8472ddc6b6f5c9da1290e901d5c77c8441c7213bd13b13ef6fe6359c", size = 681566, upload-time = "2026-10-06T20:30:52.779Z" },
    { url = "https://files.pythonhosted.org/packages/09/93/ea55f3b26fd40ec90e5b6d6c53b9ff52633cf6b87a468d9c033a727832f4/asyncpg-0.32.0-cp312-cp312-macosx_11_0_x86_64.whl", hash = "sha256:643d8d6e955a355045dddfe827d74f4f0d1dc4a18e06963a08260af838fbf093", size = 704359, upload-time = "2026-10-06T20:30:54.608Z" },
    { url = "https://files.pythonhosted.org/packages/46/2c/a3704e8675d37b168f3584661fc9f64f3021659c9b94e51cf9ab957b2bc5/asyncpg-0.32.0-cp312-cp312-manylinux_2_28_aarch64.whl", hash = "sha256:14ff79ca2574182ce258159c48978a086f9026fc121d935017b5d10c64fa3c72", size = 3707008, upload-time = "2026-10-06T20:30:56.326Z" },
    { url = "https://files.pythonhosted.org/packages/30/30/4fd8d1155b3d7a32a2c241dcb9c5d9e9bd74a59ae71ed25ef8ddb8e038e1/asyncpg-0.32.0-cp312-cp312-manylinux_2_28_x86_64.whl", hash = "sha256:54851411bee2aa51a30d0911524201fbb05f82cc0f7c248b140203db637c723d", size = 3810163, upload-time = "2026-10-06T20:30:58.114Z" },
    { url = "https://files.pythonhosted.org/packages/c1/25/5b0992d45661e1488aba775cf17a2e6c82c7d1d7e10acc71efd394760a00/asyncpg-0.32.0-cp312-cp312-musllinux_1_2_aarch64.whl", hash = "sha256:8592f0ed9c315b2117dbdc707cf3292f09a89d5b07661016a84dd881326965cf", size = 3600446, upload-time = "2026-10-06T20:30:59.946Z" },
    { url = "https://files.pythonhosted.org/packages/ea/88/1c82c6feacec813423401b5aef1a43baea951694157f4d405b2d14e80e6d/asyncpg-0.32.0-cp312-cp312-musllinux_1_2_x86_64.whl", hash = "sha256:4dbe0982cb3ded878de0867dfaeae3116faf471d484ea28b3e3da942f01fb778", size = 3764563, upload-time = "2026-10-06T20:31:01.462Z" },
    { url = "https://files.pythonhosted.org/packages/84/f5/5a3796088f0c3f7d22aaf7c48536f40b27e44b7c9603d4d7abfeca2ed97e/asyncpg-0.32.0-cp312-cp312-win32.whl", hash = "sha256:fbe1f8c788fb5df18ea8a5432dfa2473fd8f7f088025fb83d089a7c7b37e37b0", size = 551810, upload-time = "2026-10-06T20:31:03.248Z" },
    { url = "https://files.pythonhosted.org/packages/af/42/f4d333a3f67b0e7cf58ea855f9d5d9104ce38c21f2a2f22bf7dce524428c/asyncpg-0.32.0-cp312-cp312-win_amd64.whl", hash = "sha256:cd7157a86817730c3239bc687abf8186a471525d695e225c187b9a523a808a98", size = 626763, upload-time = "2026-10-06T20:31:04.927Z" },
    { url = "https://files.pythonhosted.org/packages/a8/82/9d82e16e1d0b4e2a639a2db649d4b444b8a479cd52553a9c36ba0d6320a8/asyncpg-0.32.0-cp312-cp312-win_arm64.whl", hash = "sha256:9509e21fc526f1fc27cf80ad9f9b8dde3f3e21935d46be66d649635321d3407c", size = 577288, upload-time = "2026-10-06T20:31:06.776Z" },
]

[[package]]
name = "attrs"
version = "26.1.0"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/9a/8e/82a0fe20a541c03148528be8cac2408564a6c9a0cc7e9171802bc1d26985/attrs-26.1.0.tar.gz", hash = "sha256:d03ceb89cb322a8fd706d4fb91940737b6642aa36998fe130a9bc96c985eff32", size = 952055, upload-time = "2026-03-19T14:22:25.026Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/64/b4/17d4b0b2a2dc85a6df63d1157e028ed19f90d4cd97c36717afef2bc2f395/attrs-26.1.0-py3-none-any.whl", hash = "sha256:c647aa4a12dfbad9333ca4e71fe62ddc36f4e63b2d260a37a8b83d2f043ac309", size = 67548, upload-time = "2026-03-19T14:22:23.645Z" },
]

[[package]]
name = "certifi"
version = "2026.11.20"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/51/33/4cd27639502f010084bcef7a2036391dd637439901341ce1a530f36f6e51/certifi-2026.11.20.tar.gz", hash = "sha256:af1cb240a8133f105aa52684a3a3258339d7f2fd0bd4e2812698ff5cf5588c4e", size = 128901, upload-time = "2026-11-20T23:37:49.522Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/6d/39/5eec3296860b94ac20bb8ed807725b88f6adfab3f343df592afd975f5f86/certifi-2026.11.20-py3-none-any.whl", hash = "sha256:7422df25243767b9877031a2248cb14d09ddac9beee846f4cef3d5c9191d488f", size = 127913, upload-time = "2026-11-20T23:37:48.117Z" },
]

[[package]]
name = "click"
version = "8.5.1"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/45/37/edbf1b0707709013c0cf2e8317e03d97ed29bf4cac709fe328904ae92a38/click-8.5.1.tar.gz", hash = "sha256:9bbfada76703fd1d784b83eea012e3e8c6a001a876543ef104fa56aaaeb072b4", size = 399151, upload-time = "2026-11-06T17:37:01.021Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/31/7d/164b7ffc8624fe9efb4221bf9af485d5c1e41b9ae118045d2b6dc5457d8b/click-8.5.1-py3-none-any.whl", hash = "sha256:8bb5376d2006950386f8c6427613334a2acadc5f559cb80e638d00b4df957e37", size = 126163, upload-time = "2026-11-06T17:36:59.287Z" },
]

[[package]]
name = "colorama"
version = "0.4.6"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/d8/53/6f443c9a4a8358a93a6792e2acffb9d9d5cb0a5cfd8802644b7b1c9a02e4/colorama-0.4.6.tar.gz", hash = "sha256:08695f5cb7ed6e0531a20572697297273c47b8cae5a63ffc6d6ed5c201be6e44", size = 27697, upload-time = "2022-10-25T02:36:22.414Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/d1/d6/3965ed04c63042e047cb6a3e6ed1a63a35087b6a609aa3a15ed8ac56c221/colorama-0.4.6-py2.py3-none-any.whl", hash = "sha256:4f1d9991f5acc0ca119f9d443620b77f9d6b33703e51011c16baf57afb285fc6", size = 25335, upload-time = "2022-10-25T02:36:20.889Z" },
]

[[package]]
name = "contexto-ii-nucleo"
version = "0.5.0"
source = { virtual = "." }
dependencies = [
    { name = "alembic" },
    { name = "asyncpg" },
    { name = "fastapi" },
    { name = "httpx" },
    { name = "jsonschema", extra = ["format-nongpl"] },
    { name = "pydantic-settings" },
    { name = "pyyaml" },
    { name = "sqlalchemy", extra = ["asyncio"] },
    { name = "uvicorn" },
]

[package.dev-dependencies]
dev = [
    { name = "mypy" },
    { name = "pytest" },
    { name = "pytest-asyncio" },
    { name = "ruff" },
    { name = "types-jsonschema" },
    { name = "types-pyyaml" },
]

[package.metadata]
requires-dist = [
    { name = "alembic", specifier = ">=1.14,<2" },
    { name = "asyncpg", specifier = ">=0.30,<1" },
    { name = "fastapi", specifier = ">=0.115,<1" },
    { name = "httpx", specifier = ">=0.28,<1" },
    { name = "jsonschema", extras = ["format-nongpl"], specifier = ">=4.23,<5" },
    { name = "pydantic-settings", specifier = ">=2.7,<3" },
    { name = "pyyaml", specifier = ">=6.0,<7" },
    { name = "sqlalchemy", extras = ["asyncio"], specifier = ">=2.0,<3" },
    { name = "uvicorn", specifier = ">=0.34,<1" },
]

[package.metadata.requires-dev]
dev = [
    { name = "mypy", specifier = ">=1.14,<2" },
    { name = "pytest", specifier = ">=8.3,<10" },
    { name = "pytest-asyncio", specifier = ">=1,<2" },
    { name = "ruff", specifier = ">=0.11,<1" },
    { name = "types-jsonschema", specifier = ">=4.23" },
    { name = "types-pyyaml", specifier = ">=6.0" },
]

[[package]]
name = "fastapi"
version = "0.165.0"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "annotated-doc" },
    { name = "anyio" },
    { name = "opentelemetry-api" },
    { name = "pydantic" },
    { name = "starlette" },
    { name = "typing-extensions" },
    { name = "typing-inspection" },
]
sdist = { url = "https://files.pythonhosted.org/packages/27/f9/e7820ef181026fea100bde02d811445bf8e883362d7092b6928767147056/fastapi-0.165.0.tar.gz", hash = "sha256:dd94d4128319c1e1d50535ab023ab698f850a4d2822f0e181747b46f4ff3c0ab", size = 557984, upload-time = "2026-11-18T19:15:37.076Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/c4/c1/3b74c030262a1b38b1fee180f80b4007bbc11c9ac12028cb18c7bcecaec9/fastapi-0.165.0-py3-none-any.whl", hash = "sha256:896f48462042bb4f162147eb8fac7e858753dc1f486765709baf105d70e4fc5b", size = 159475, upload-time = "2026-11-18T19:15:35.345Z" },
]

[[package]]
name = "fqdn"
version = "1.6.0"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/02/01/248d44fbda9e78fa1a7b5a475194bef4c4a3e285db286419f3bb42f2efdf/fqdn-1.6.0.tar.gz", hash = "sha256:e39bf62e2a9481aa2cb780554fdfd944dd8ee5f230eb831684d539cbafed8de2", size = 130737, upload-time = "2026-09-28T05:43:35.482Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/15/d5/a8f9149b97cced9e1f4bff92ff0b6206120e2c853ae774d7020d6ecd8fa8/fqdn-1.6.0-py3-none-any.whl", hash = "sha256:6c793c312ccfa29981e1135b3ef5e1277ebe639731a6b0f7350d90e96e63f0b4", size = 12569, upload-time = "2026-09-28T05:43:33.951Z" },
]

[[package]]
name = "greenlet"
version = "3.5.6"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/3e/6e/0091f175ccd02b02bc8811bbcbcc6ac2e980be116e3b2f7a736ca322bf84/greenlet-3.5.6.tar.gz", hash = "sha256:8e67c43bdfc88d5fee6db0d3e40175b362fc95fb85f0412d233b9b203c53a575", size = 207653, upload-time = "2026-09-14T15:42:51.806Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/72/18/3fc6d951466ae9a2a688edcddde3b2e388da0a8244e0caf7117bbeb0eb95/greenlet-3.5.6-cp312-cp312-macosx_11_0_universal2.whl", hash = "sha256:a5876d0a60355af98d535c47f6cd6eb0f8a432396dab26845d380b92f8412422", size = 295668, upload-time = "2026-09-14T14:22:33.241Z" },
    { url = "https://files.pythonhosted.org/packages/27/89/366d2af5061eeefa5012f510d95a99c8620dcc457609838db4d538820318/greenlet-3.5.6-cp312-cp312-manylinux_2_24_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:e85880b538e59a59f55117b81f208a6660ad5ac328aad9305f812d9b8bc67a0f", size = 611700, upload-time = "2026-09-14T15:12:01.962Z" },
    { url = "https://files.pythonhosted.org/packages/54/1c/07f133f865fd58ae593dd2bbec3144acaee9b04ffe2eb48c6e121747ceef/greenlet-3.5.6-cp312-cp312-manylinux_2_24_ppc64le.manylinux_2_28_ppc64le.whl", hash = "sha256:f0ba7c2a329d650628f4c8572fd1db29f0a59dd70a3e3e0710dcf18a35cce9d8", size = 624223, upload-time = "2026-09-14T15:20:42.459Z" },
    { url = "https://files.pythonhosted.org/packages/a7/f2/844dc823ff2752ad049caa6b59d57e4572f9c445934b02d3518f4c67197c/greenlet-3.5.6-cp312-cp312-manylinux_2_24_s390x.manylinux_2_28_s390x.whl", hash = "sha256:ee7d9da3bf493909cf811a3f038840cb34fab5ae2956b8a263919f6e289ab188", size = 629529, upload-time = "2026-09-14T15:25:06.354Z" },
    { url = "https://files.pythonhosted.org/packages/66/6a/1594f3869c57c149abdb380492529e04d4c0229b5e4d79572c5bd0aaa673/greenlet-3.5.6-cp312-cp312-manylinux_2_24_x86_64.manylinux_2_28_x86_64.whl", hash = "sha256:975736b002ed080d124cf81a79cb7e05cb26d6b3f5c7a7b651c0fcce70353aa1", size = 621404, upload-time = "2026-09-14T14:35:59.027Z" },
    { url = "https://files.pythonhosted.org/packages/c0/42/b1f8dbc89a53b9e77859fc1ad1627d106fc361daa3ea4bdf43a91ebb4338/greenlet-3.5.6-cp312-cp312-manylinux_2_39_riscv64.whl", hash = "sha256:71890d5247020c25c21a6b65202782bfc281d4e6e244842419d30e3492bb6dcc", size = 432385, upload-time = "2026-09-14T15:28:37.369Z" },
    { url = "https://files.pythonhosted.org/packages/a2/f5/33e5c9e48178b9259fd000f8f45caa4a65036f65d3d0c06a602f570f025d/greenlet-3.5.6-cp312-cp312-musllinux_1_2_aarch64.whl", hash = "sha256:0616b8f878098c5681fd8f0dc92d887551717402342a70f0abcbfea5f5ad8a44", size = 1584998, upload-time = "2026-09-14T15:10:06.653Z" },
    { url = "https://files.pythonhosted.org/packages/ef/31/9b4e140bc24d0ad7927ebd651f5608b0acc2334d061748c3b6ad19085cfa/greenlet-3.5.6-cp312-cp312-musllinux_1_2_x86_64.whl", hash = "sha256:3dbb4596a6a4e5d47121a33ff20533a81e60f302d9e67b69909a8bc21a43f0a7", size = 1647568, upload-time = "2026-09-14T14:35:49.787Z" },
    { url = "https://files.pythonhosted.org/packages/c3/71/d79f1791f824f8ff15c2978746640467ae932a2365e0201069f7f272395f/greenlet-3.5.6-cp312-cp312-win_amd64.whl", hash = "sha256:7ac4abb3877c43af320392c664774eef6fa2cc063c79a55fc02d844a3cbe7395", size = 324203, upload-time = "2026-09-14T14:22:54.504Z" },
    { url = "https://files.pythonhosted.org/packages/63/af/42aca4d56e8cb321912203069d8d34734cb288222f10ad2ae102718cc577/greenlet-3.5.6-cp312-cp312-win_arm64.whl", hash = "sha256:301102a49120b095e72a7838792b41233975fc1c155daec6d98f81c00c9280e0", size = 308310, upload-time = "2026-09-14T14:24:03.008Z" },
]

[[package]]
name = "h11"
version = "0.16.0"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/01/ee/02a2c011bdab74c6fb3c75474d40b3052059d95df7e73351460c8588d963/h11-0.16.0.tar.gz", hash = "sha256:4e35b956cf45792e4caa5885e69fba00bdbc6ffafbfa020300e549b208ee5ff1", size = 101250, upload-time = "2025-04-24T03:35:25.427Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/04/4b/29cac41a4d98d144bf5f6d33995617b185d14b22401f75ca86f384e87ff1/h11-0.16.0-py3-none-any.whl", hash = "sha256:63cf8bbe7522de3bf65932fda1d9c2772064ffb3dae62d55932da54b31cb6c86", size = 37515, upload-time = "2025-04-24T03:35:24.344Z" },
]

[[package]]
name = "httpcore"
version = "1.0.9"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "certifi" },
    { name = "h11" },
]
sdist = { url = "https://files.pythonhosted.org/packages/06/94/82699a10bca87a5556c9c59b5963f2d039dbd239f25bc2a63907a05a14cb/httpcore-1.0.9.tar.gz", hash = "sha256:6e34463af53fd2ab5d807f399a9b45ea31c3dfa2276f15a2c3f00afff6e176e8", size = 85484, upload-time = "2025-04-24T22:06:22.219Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/7e/f5/f66802a942d491edb555dd61e3a9961140fd64c90bce1eafd741609d334d/httpcore-1.0.9-py3-none-any.whl", hash = "sha256:2d400746a40668fc9dec9810239072b40b4484b640a8c38fd654a024c7a1bf55", size = 78784, upload-time = "2025-04-24T22:06:20.566Z" },
]

[[package]]
name = "httpx"
version = "0.29.0"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "anyio" },
    { name = "certifi" },
    { name = "httpcore" },
    { name = "idna" },
]
sdist = { url = "https://files.pythonhosted.org/packages/9a/d5/b4d2c4d397b7c0222635cd069098f232fb5cba31f6749e77b339e263b52c/httpx-0.29.0.tar.gz", hash = "sha256:700928ee6c1f4213795e67c47eba8f8553639069fea89199f71d654e38edc593", size = 141642, upload-time = "2026-11-26T15:58:37.028Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/82/c6/dddba524648da23345e446e6413530474e19e44122dba752d34ae7c4ae57/httpx-0.29.0-py3-none-any.whl", hash = "sha256:6734dcf742ced6e8018e45d3f9f7728975b6b3e1085a24f3e2c056069d858bd1", size = 73532, upload-time = "2026-11-26T15:58:35.703Z" },
]

[[package]]
name = "idna"
version = "3.20"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/f5/08/8eea9d4b8302028f3abb2c0813953f7aec26d33b7a8960ed760e65ff29fa/idna-3.20.tar.gz", hash = "sha256:a7db850025b95ded1eae8a46181a1a6c56c92c96f0e2b005d9ff8dc0210cab44", size = 216463, upload-time = "2026-09-17T14:11:04.752Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/58/a2/bb081bab032533a855d44de1d56f8e8426114ff1ba5d1f07a438a0a654f8/idna-3.20-py3-none-any.whl", hash = "sha256:ab7ae7122974553370f0bdb919e1a960b2cd1bc1ef0276416d896db81c14582c", size = 69583, upload-time = "2026-09-17T14:11:03.168Z" },
]

[[package]]
name = "iniconfig"
version = "2.3.1"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/01/e1/2069291243c926a2ff1cd706c7f3eeb9b62144bf60f77c9fb9ff2fb26bd3/iniconfig-2.3.1.tar.gz", hash = "sha256:67f4b9c50da0dedf52af349e7749a80a9057a5031199791b906c3bb3ae878960", size = 21209, upload-time = "2026-10-06T22:48:38.076Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/56/43/4ca9e49d27a1fcf6bece6f6aec0ea46bb9112489b93d4b688fb415457bdb/iniconfig-2.3.1-py3-none-any.whl", hash = "sha256:9121e2c1fdb355232495be3194c8dfe87ccc2d5dee45947b78e68f499790d7a7", size = 7552, upload-time = "2026-10-06T22:48:36.959Z" },
]

[[package]]
name = "isoduration"
version = "20.11.0"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "arrow" },
]
sdist = { url = "https://files.pythonhosted.org/packages/7c/1a/3c8edc664e06e6bd06cce40c6b22da5f1429aa4224d0c590f3be21c91ead/isoduration-20.11.0.tar.gz", hash = "sha256:ac2f9015137935279eac671f94f89eb00584f940f5dc49462a0c4ee692ba1bd9", size = 11649, upload-time = "2020-11-01T11:00:00.312Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/7b/55/e5326141505c5d5e34c5e0935d2908a74e4561eca44108fbfb9c13d2911a/isoduration-20.11.0-py3-none-any.whl", hash = "sha256:b2904c2a4228c3d44f409c8ae8e2370eb21a26f7ac2ec5446df141dde3452042", size = 11321, upload-time = "2020-11-01T10:59:58.02Z" },
]

[[package]]
name = "jsonpointer"
version = "3.12"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/46/cb/2c3112a061a718d93866c2555dad1e9d53865e4703d0f3be550d252b277b/jsonpointer-3.12.tar.gz", hash = "sha256:7a3dcc11b64053eaa9c549e85e413f8d40a075215f793a331bed9182a14251ae", size = 23217, upload-time = "2026-11-11T09:34:22.894Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/72/07/3c953fceee478798f6bdf7b39e0da0793f437e8b5f9e9e1360fba32fb25c/jsonpointer-3.12-py3-none-any.whl", hash = "sha256:89f391335ee2719ae72149e1bf30a4d4c7c5d92f15a3f53faa8d20cc7c6c7f19", size = 10562, upload-time = "2026-11-11T09:34:21.711Z" },
]

[[package]]
name = "jsonschema"
version = "4.26.0"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "attrs" },
    { name = "jsonschema-specifications" },
    { name = "referencing" },
    { name = "rpds-py" },
]
sdist = { url = "https://files.pythonhosted.org/packages/b3/fc/e067678238fa451312d4c62bf6e6cf5ec56375422aee02f9cb5f909b3047/jsonschema-4.26.0.tar.gz", hash = "sha256:0c26707e2efad8aa1bfc5b7ce170f3fccc2e4918ff85989ba9ffa9facb2be326", size = 366583, upload-time = "2026-01-07T13:41:07.246Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/69/90/f63fb5873511e014207a475e2bb4e8b2e570d655b00ac19a9a0ca0a385ee/jsonschema-4.26.0-py3-none-any.whl", hash = "sha256:d489f15263b8d200f8387e64b4c3a75f06629559fb73deb8fdfb525f2dab50ce", size = 90630, upload-time = "2026-01-07T13:41:05.306Z" },
]

[package.optional-dependencies]
format-nongpl = [
    { name = "fqdn" },
    { name = "idna" },
    { name = "isoduration" },
    { name = "jsonpointer" },
    { name = "rfc3339-validator" },
    { name = "rfc3986-validator" },
    { name = "rfc3987-syntax" },
    { name = "uri-template" },
    { name = "webcolors" },
]

[[package]]
name = "jsonschema-specifications"
version = "2025.9.1"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "referencing" },
]
sdist = { url = "https://files.pythonhosted.org/packages/19/74/a633ee74eb36c44aa6d1095e7cc5569bebf04342ee146178e2d36600708b/jsonschema_specifications-2025.9.1.tar.gz", hash = "sha256:b540987f239e745613c7a9176f3edb72b832a4ac465cf02712288397832b5e8d", size = 32855, upload-time = "2025-09-08T01:34:59.186Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/41/45/1a4ed80516f02155c51f51e8cedb3c1902296743db0bbc66608a0db2814f/jsonschema_specifications-2025.9.1-py3-none-any.whl", hash = "sha256:98802fee3a11ee76ecaca44429fda8a41bff98b00a0f2838151b113f210cc6fe", size = 18437, upload-time = "2025-09-08T01:34:57.871Z" },
]

[[package]]
name = "lark"
version = "1.3.1"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/da/34/28fff3ab31ccff1fd4f6c7c7b0ceb2b6968d8ea4950663eadcb5720591a0/lark-1.3.1.tar.gz", hash = "sha256:b426a7a6d6d53189d318f2b6236ab5d6429eaf09259f1ca33eb716eed10d2905", size = 382732, upload-time = "2025-10-27T18:25:56.653Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/82/3d/14ce75ef66813643812f3093ab17e46d3a206942ce7376d31ec2d36229e7/lark-1.3.1-py3-none-any.whl", hash = "sha256:c629b661023a014c37da873b4ff58a817398d12635d3bbb2c5a03be7fe5d1e12", size = 113151, upload-time = "2025-10-27T18:25:54.882Z" },
]

[[package]]
name = "librt"
version = "0.17.0"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "mypy-extensions" },
]
sdist = { url = "https://files.pythonhosted.org/packages/ed/82/9b31a8cd0fe33fde43132f43d2dab766976afc0d3d0763ea6082c4385b22/librt-0.17.0.tar.gz", hash = "sha256:fd18d1f708f78577556a7d76505048b9e3ad6ff61b8d9c91616a5a3f1e6c770b", size = 240190, upload-time = "2026-11-19T14:10:49.327Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/6e/23/7f40d7dd063cd08f9851f785838cdb5e996cef631909aa519f7788a78bd4/librt-0.17.0-cp312-cp312-macosx_10_13_x86_64.whl", hash = "sha256:9938482372790c93c15d6962a5216312be2baac6bbb0deff8b2ae308ef358829", size = 176621, upload-time = "2026-11-19T14:08:46.767Z" },
    { url = "https://files.pythonhosted.org/packages/1f/d3/64490c89bb0cbccba16a5c13118a8970f60e8dba86a0fd6f2ccb4a7c01e1/librt-0.17.0-cp312-cp312-macosx_11_0_arm64.whl", hash = "sha256:766b874a93f499ad64b33f0d75c993e218cc113c74f651bb9867f275c92b4059", size = 178458, upload-time = "2026-11-19T14:08:48.051Z" },
    { url = "https://files.pythonhosted.org/packages/c8/48/0febcc7e15999caa97a3af1f51a5f1a13b485738150491eb620f54ef3eb7/librt-0.17.0-cp312-cp312-manylinux2014_aarch64.manylinux_2_17_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:3e8ab915c48e949dfcb0a2b299af96a6707d561fa7079a21169a4bb2aafc45e0", size = 590405, upload-time = "2026-11-19T14:08:49.216Z" },
    { url = "https://files.pythonhosted.org/packages/08/25/ffb635dbb677925d64fbb81b8a5cc94f532662d4a1bc9fef534dc6695270/librt-0.17.0-cp312-cp312-manylinux2014_i686.manylinux_2_17_i686.manylinux_2_28_i686.whl", hash = "sha256:198560588a78f95bcd726711bee28c61dafd65622a0f2056e826d062f064eab1", size = 583127, upload-time = "2026-11-19T14:08:50.878Z" },
    { url = "https://files.pythonhosted.org/packages/62/53/45b4ee63e3092ab25bbec64ecd379f09770490c0376021e1be3a2a005d96/librt-0.17.0-cp312-cp312-manylinux2014_ppc64le.manylinux_2_17_ppc64le.manylinux_2_28_ppc64le.whl", hash = "sha256:6f64afeb41ba5c78e768a16a55a7380ae9cac8eb34043f2d25a1597ce814ffbb", size = 599966, upload-time = "2026-11-19T14:08:52.132Z" },
    { url = "https://files.pythonhosted.org/packages/12/7d/cc942cf3088e1544053ec36bd3a8266a755251eeb2c3cb5329eab54c80a3/librt-0.17.0-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl", hash = "sha256:afa8a6a1916f155e6f35c48d6cb547849af79e07060e36b6aaec1d1c63dc3c7e", size = 623563, upload-time = "2026-11-19T14:08:53.32Z" },
    { url = "https://files.pythonhosted.org/packages/1f/fd/dc9e1107c52de433e7c800cce388a2067f7b7348b41b7f48797da18010e1/librt-0.17.0-cp312-cp312-manylinux_2_34_riscv64.manylinux_2_39_riscv64.whl", hash = "sha256:ad387ab88a78578fcce8fc871a740f27cd321d0168266eac1e0c8fa91a4abeff", size = 634322, upload-time = "2026-11-19T14:08:54.633Z" },
    { url = "https://files.pythonhosted.org/packages/b3/ca/91172e4c888c0bdb7c2976d2220913675c0f8df7154ea566a90aa08a9d54/librt-0.17.0-cp312-cp312-musllinux_1_2_aarch64.whl", hash = "sha256:477051a5c98895a0a6ea67cf33b84618adc10dac28f348efc287e170913097cf", size = 640205, upload-time = "2026-11-19T14:08:55.869Z" },
    { url = "https://files.pythonhosted.org/packages/a1/33/89f0e64bed24fe7348c7107de1e65dd9ff85fa984997efbda1063b67a547/librt-0.17.0-cp312-cp312-musllinux_1_2_i686.whl", hash = "sha256:eaef1bcf036ffbaa0a8ed5eea8c5b3810248b80bd4c135eba8d82ca88acf8640", size = 642688, upload-time = "2026-11-19T14:08:57.142Z" },
    { url = "https://files.pythonhosted.org/packages/88/57/8e25907e4d46dffef28ea24c9fd00d45f1e466098492c8b6e108b6b9c1f9/librt-0.17.0-cp312-cp312-musllinux_1_2_ppc64le.whl", hash = "sha256:484f2a702f38474ef71deca7cef41051dccf4bc95b930b3f5fdbe86bec31cb72", size = 648731, upload-time = "2026-11-19T14:08:58.33Z" },
    { url = "https://files.pythonhosted.org/packages/17/86/b0a391bd0e63411351a312e185bd7fdcb51914cd7a9d8de526b4827abe80/librt-0.17.0-cp312-cp312-musllinux_1_2_riscv64.whl", hash = "sha256:66e4c15d8be0925f309c0d2b73e8dcc10a943c839e3ac4fa2b120ba6c6b3ea93", size = 632601, upload-time = "2026-11-19T14:08:59.489Z" },
    { url = "https://files.pythonhosted.org/packages/e3/5e/2d33a4e2bea5f5a30c641c7628770045a39850db4129ecd529015e00222f/librt-0.17.0-cp312-cp312-musllinux_1_2_x86_64.whl", hash = "sha256:d5ce86ceb3adedb4f26d8e39de1f96483f4c348c32874deee7622314157f7dcd", size = 671611, upload-time = "2026-11-19T14:09:00.786Z" },
    { url = "https://files.pythonhosted.org/packages/10/4b/ba3a6cab4e5e89b3b9b5df31ca2846012e159cb8f15b323cfc7d54fe16fc/librt-0.17.0-cp312-cp312-win32.whl", hash = "sha256:141397d9905db1ed882c34fdd77be46738ceedbbfbc1a2a18286bb76037fa1b4", size = 115647, upload-time = "2026-11-19T14:09:02.15Z" },
    { url = "https://files.pythonhosted.org/packages/a9/63/9c82f531f34dcbf9573b7f0d0b2e07e7ef82dc9e1078f708b129ac990e49/librt-0.17.0-cp312-cp312-win_amd64.whl", hash = "sha256:1c172aef403e2f26d0ea7c68201e8137cc0f349773202bea6bfbe82777bcdb91", size = 139474, upload-time = "2026-11-19T14:09:03.288Z" },
    { url = "https://files.pythonhosted.org/packages/6e/c2/74d86aaa6ff0e9566256e243a828954534f38c6e7367bdfd8f0ba3f66436/librt-0.17.0-cp312-cp312-win_arm64.whl", hash = "sha256:e88bc3bdae31338b1c6b6d7a850d03b4cb0a7376a184179ccc1270f1c3f0a870", size = 120765, upload-time = "2026-11-19T14:09:04.323Z" },
]

[[package]]
name = "mako"
version = "1.4.3"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "markupsafe" },
]
sdist = { url = "https://files.pythonhosted.org/packages/5a/09/e07c4b5579a79f4b16f8d4f29f6c54514ac787c4ad506b8c4f28a0e6b0bf/mako-1.4.3.tar.gz", hash = "sha256:cd6537fe88d5fec315c55c2f8529bc4ce7a9a352ad7db3eeaa6a66e2dd4ec37a", size = 412799, upload-time = "2026-09-22T20:54:31.509Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/6d/a0/053d6af3e8f871e0073b4a36732d9e65be77a72e5434c31b94f6af78a6bb/mako-1.4.3-py3-none-any.whl", hash = "sha256:723296007c870bfd6b3f0c3230dba7198096e5269297ebf5e4eff9e7ffa39d4f", size = 80164, upload-time = "2026-09-22T20:54:33.128Z" },
]

[[package]]
name = "markupsafe"
version = "3.0.4"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/38/9b/e422a865e1d5d57d0e509b4e0bf1c1a70a7f6382c29a5aa428df994c8bc8/markupsafe-3.0.4.tar.gz", hash = "sha256:2e9ad7dd851bf45fab9f75cbff4cb493fee9979e8d8c7c9c3ee119022518edd6", size = 153777, upload-time = "2026-10-02T23:07:22.29Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/81/09/4c59d56b8461ae8eb0d8ba34bb25b7e618547044679d58a82ef9b2479fc1/markupsafe-3.0.4-cp312-cp312-macosx_10_13_x86_64.whl", hash = "sha256:61631e08084be9e21a8967ec3139c7616ed7c5e9368e05c86d1b39562c8a57b6", size = 11658, upload-time = "2026-10-02T23:04:51.876Z" },
    { url = "https://files.pythonhosted.org/packages/a2/f0/d6613774d86fbf6d145751d43c59875e47a6f9f17daee0aef173bd36d90e/markupsafe-3.0.4-cp312-cp312-macosx_11_0_arm64.whl", hash = "sha256:0930db9bdc62d22944e10b066448bb65dc9abe9112880c7cab8da54db4284d5f", size = 12050, upload-time = "2026-10-02T23:04:52.931Z" },
    { url = "https://files.pythonhosted.org/packages/0d/f2/8f18e0b806eb13c1f8d07d917a720831ead54253a6dec011fbc78098a6f8/markupsafe-3.0.4-cp312-cp312-manylinux2014_aarch64.manylinux_2_17_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:6a45c3d514f2436064db00d7fc8778d888f0236ebfed649b53d13a59e69ad51b", size = 24363, upload-time = "2026-10-02T23:04:53.895Z" },
    { url = "https://files.pythonhosted.org/packages/60/ce/fa07dbe8a5675558fa36dea033e19995bc783de2dec5f540ccb9030b06aa/markupsafe-3.0.4-cp312-cp312-manylinux2014_armv7l.manylinux_2_17_armv7l.manylinux_2_31_armv7l.whl", hash = "sha256:1e1451fab512d1bcc3dc26988ec1edb0b82c2db909132872cd9356070a6b63df", size = 28525, upload-time = "2026-10-02T23:04:54.905Z" },
    { url = "https://files.pythonhosted.org/packages/85/40/be87c01f3868ec217f8a2015089d71c22c8c5a75324822e5ed1cdd87210d/markupsafe-3.0.4-cp312-cp312-manylinux2014_ppc64le.manylinux_2_17_ppc64le.manylinux_2_28_ppc64le.whl", hash = "sha256:bd3ce56ae2cbae3ba82b683bc425cd7e48d2ed8b10f3e818186b6f5646d9271c", size = 24733, upload-time = "2026-10-02T23:04:56.229Z" },
    { url = "https://files.pythonhosted.org/packages/4f/a7/aeedb5140afa41fc74c225e9184ab96723a6e873b6ee1c9fede7283456d8/markupsafe-3.0.4-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl", hash = "sha256:8e124f974786f831d6043728e38296969d3579db8896fe004682f5758e613581", size = 22985, upload-time = "2026-10-02T23:04:57.521Z" },
    { url = "https://files.pythonhosted.org/packages/c3/fc/e91352bb08c6a59da3ef0909d457bf95a5f5908fbf151b30a06d9dbcfbb4/markupsafe-3.0.4-cp312-cp312-manylinux_2_31_riscv64.manylinux_2_39_riscv64.whl", hash = "sha256:c02e8f18bdedba082cef725942ac823b9b60656db07f7e265cb31618dfd00d77", size = 22001, upload-time = "2026-10-02T23:04:58.597Z" },
    { url = "https://files.pythonhosted.org/packages/5d/f8/bffee5e7d2a3deb59748a797650a48af7e672025cf641a79344a771ad106/markupsafe-3.0.4-cp312-cp312-musllinux_1_2_aarch64.whl", hash = "sha256:9f098115c247e11d138ab83a28fa0323c77015007ea2df73ba5fd714dfefd67c", size = 23793, upload-time = "2026-10-02T23:04:59.686Z" },
    { url = "https://files.pythonhosted.org/packages/ed/59/b853d6628ecb4d658e1d637224846d5e9bb4adf4f8df97f3be9f29dce2ec/markupsafe-3.0.4-cp312-cp312-musllinux_1_2_armv7l.whl", hash = "sha256:d5f93ebbeb8032d47e349328ec8662d973d9b05a70b3c35df1f91fe419b84749", size = 22640, upload-time = "2026-10-02T23:05:00.768Z" },
    { url = "https://files.pythonhosted.org/packages/09/b2/1506df394f0f075797c418d0301498f49e43be194e3ffcb49e6fe6ccf022/markupsafe-3.0.4-cp312-cp312-musllinux_1_2_ppc64le.whl", hash = "sha256:64511c54db4e4987aef4c41923235927428729e8174c5dba488429be70a998ed", size = 24074, upload-time = "2026-10-02T23:05:01.813Z" },
    { url = "https://files.pythonhosted.org/packages/c7/81/5ed69cda630ac69ef60d06c09ba5a7f84ff66a2e28cf986fd5614ab3c6e6/markupsafe-3.0.4-cp312-cp312-musllinux_1_2_riscv64.whl", hash = "sha256:e1a622f13970d81f95d0c72f9dc090dce9085fccfa4c9f2174377ee32bd15786", size = 21563, upload-time = "2026-10-02T23:05:03.239Z" },
    { url = "https://files.pythonhosted.org/packages/0c/fe/fb1e79be0fea60aa32602ebefc9c35a82bb42b4df157285ab7dfec12341a/markupsafe-3.0.4-cp312-cp312-musllinux_1_2_x86_64.whl", hash = "sha256:c9a7f43c0b202b334cc9184af09bb8f21d3a209e038efaf106936fb69e6b026e", size = 23048, upload-time = "2026-10-02T23:05:04.479Z" },
    { url = "https://files.pythonhosted.org/packages/c8/52/7632a53360671a9b750cdbabaf9cdd89f18b42248b8e4cb42c0b0296e459/markupsafe-3.0.4-cp312-cp312-win32.whl", hash = "sha256:f0ec3b750b59375eab5b0fb2b9254810c00a3375be6d789899f1055a1d556237", size = 14108, upload-time = "2026-10-02T23:05:05.513Z" },
    { url = "https://files.pythonhosted.org/packages/3f/bf/62495e180b7000aaf30000fff849e933f74264638057176cf46852500adc/markupsafe-3.0.4-cp312-cp312-win_amd64.whl", hash = "sha256:11935df9bf455ed0c04eb87bcd720f02b1fe5e02128a9430f23aed6f93336fc7", size = 14303, upload-time = "2026-10-02T23:05:06.538Z" },
    { url = "https://files.pythonhosted.org/packages/c5/8e/4c24208776a65878d656996945aacfbfe010d3720d1a98fc0eb8491fc03b/markupsafe-3.0.4-cp312-cp312-win_arm64.whl", hash = "sha256:a4bbd2d87dd233b9fc5812160c3d0ffbe42edc22a26ce0469f58479ede633fe9", size = 14174, upload-time = "2026-10-02T23:05:07.617Z" },
]

[[package]]
name = "mypy"
version = "1.20.2"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "librt", marker = "platform_python_implementation != 'PyPy'" },
    { name = "mypy-extensions" },
    { name = "pathspec" },
    { name = "typing-extensions" },
]
sdist = { url = "https://files.pythonhosted.org/packages/04/af/e3d4b3e9ec91a0ff9aabfdb38692952acf49bbb899c2e4c29acb3a6da3ae/mypy-1.20.2.tar.gz", hash = "sha256:e8222c26daaafd9e8626dec58ae36029f82585890589576f769a650dd20fd665", size = 3817349, upload-time = "2026-04-21T17:12:28.473Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/71/4e/7560e4528db9e9b147e4c0f22660466bf30a0a1fe3d63d1b9d3b0fd354ee/mypy-1.20.2-cp312-cp312-macosx_10_13_x86_64.whl", hash = "sha256:4dbfcf869f6b0517f70cf0030ba6ea1d6645e132337a7d5204a18d8d5636c02b", size = 14539393, upload-time = "2026-04-21T17:07:12.52Z" },
    { url = "https://files.pythonhosted.org/packages/32/d9/34a5efed8124f5a9234f55ac6a4ced4201e2c5b81e1109c49ad23190ec8c/mypy-1.20.2-cp312-cp312-macosx_11_0_arm64.whl", hash = "sha256:4b6481b228d072315b053210b01ac320e1be243dc17f9e5887ef167f23f5fae4", size = 13361642, upload-time = "2026-04-21T17:06:53.742Z" },
    { url = "https://files.pythonhosted.org/packages/d1/14/eb377acf78c03c92d566a1510cda8137348215b5335085ef662ab82ecd3a/mypy-1.20.2-cp312-cp312-manylinux2014_aarch64.manylinux_2_17_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:34397cdced6b90b836e38182076049fdb41424322e0b0728c946b0939ebdf9f6", size = 13740347, upload-time = "2026-04-21T17:12:04.73Z" },
    { url = "https://files.pythonhosted.org/packages/b9/94/7e4634a32b641aa1c112422eed1bbece61ee16205f674190e8b536f884de/mypy-1.20.2-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl", hash = "sha256:a5da6976f20cae27059ea8d0c86e7cef3de720e04c4bb9ee18e3690fdb792066", size = 14734042, upload-time = "2026-04-21T17:07:43.16Z" },
    { url = "https://files.pythonhosted.org/packages/7a/f3/f7e62395cb7f434541b4491a01149a4439e28ace4c0c632bbf5431e92d1f/mypy-1.20.2-cp312-cp312-musllinux_1_2_x86_64.whl", hash = "sha256:56908d7e08318d39f85b1f0c6cfd47b0cac1a130da677630dac0de3e0623e102", size = 14964958, upload-time = "2026-04-21T17:11:00.665Z" },
    { url = "https://files.pythonhosted.org/packages/3e/0d/47e3c3a0ec2a876e35aeac365df3cac7776c36bbd4ed18cc521e1b9d255b/mypy-1.20.2-cp312-cp312-win_amd64.whl", hash = "sha256:d52ad8d78522da1d308789df651ee5379088e77c76cb1994858d40a426b343b9", size = 10911340, upload-time = "2026-04-21T17:10:49.179Z" },
    { url = "https://files.pythonhosted.org/packages/d6/b2/6c852d72e0ea8b01f49da817fb52539993cde327e7d010e0103dc12d0dac/mypy-1.20.2-cp312-cp312-win_arm64.whl", hash = "sha256:785b08db19c9f214dc37d65f7c165d19a30fcecb48abfa30f31b01b5acaabb58", size = 9833947, upload-time = "2026-04-21T17:09:05.267Z" },
    { url = "https://files.pythonhosted.org/packages/28/9a/f23c163e25b11074188251b0b5a0342625fc1cdb6af604757174fa9acc9b/mypy-1.20.2-py3-none-any.whl", hash = "sha256:a94c5a76ab46c5e6257c7972b6c8cff0574201ca7dc05647e33e795d78680563", size = 2637314, upload-time = "2026-04-21T17:05:54.5Z" },
]

[[package]]
name = "mypy-extensions"
version = "1.2.0"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/d0/6f/43edf3be2748d0e40974a5ee046a8bb4c9961a4bdd3e7d5c6dcbf32d1af6/mypy_extensions-1.2.0.tar.gz", hash = "sha256:c6e275a07f1c2fc096b62940452d0eaa3f3af7de45d704787866240a7c6d5a51", size = 6566, upload-time = "2026-11-03T16:26:33.692Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/b5/99/7b1adac7e97ce7bbda34792dc6e9b2f5cc5cffd1875883f78a818b2a2687/mypy_extensions-1.2.0-py3-none-any.whl", hash = "sha256:993e7a20aa5671eb41a7132cf555af30062da99729601601b9a8382b11cae768", size = 5114, upload-time = "2026-11-03T16:26:32.731Z" },
]

[[package]]
name = "opentelemetry-api"
version = "1.45.2"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "typing-extensions" },
]
sdist = { url = "https://files.pythonhosted.org/packages/19/14/cf3a6b6448849656e1e5f4e2101f3988dc6789724050096aba1bc5ccf592/opentelemetry_api-1.45.2.tar.gz", hash = "sha256:d7b0008e21e5fd61cbe7a7f34ca3b6905a78ab677d9bc395e299359c75cda6b4", size = 73277, upload-time = "2026-10-29T17:29:37.888Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/a9/2d/610db864d7513158cebb8f36cc88e67e73bd6c7aa1905ef18d89e1281c81/opentelemetry_api-1.45.2-py3-none-any.whl", hash = "sha256:2cbd737377e710ee740d261c94e93fa0f08e6d037c18f17513cc0a2d94479a34", size = 60335, upload-time = "2026-10-29T17:29:06.955Z" },
]

[[package]]
name = "packaging"
version = "26.4"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/c3/75/ffb1dc0ed12352139fb4ca0e3fde4325a23e3d0f3f40efe89717bc4f557b/packaging-26.4.tar.gz", hash = "sha256:c4b671c41ddb9bf26e543c37723610d28fb6bf7affc4da17cf048d419d2c062a", size = 355877, upload-time = "2026-11-23T21:44:11.152Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/ba/7b/5504f91c9c2733f693d7759e50ede5d27119d4da7e5836c46d3b5ff81d56/packaging-26.4-py3-none-any.whl", hash = "sha256:81383611a09c1bc0b08b76e0fd5829d7c6824c65b27a6aee339da133f4233ea2", size = 140049, upload-time = "2026-11-23T21:44:09.531Z" },
]

[[package]]
name = "pathspec"
version = "1.1.1"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/5a/82/42f767fc1c1143d6fd36efb827202a2d997a375e160a71eb2888a925aac1/pathspec-1.1.1.tar.gz", hash = "sha256:17db5ecd524104a120e173814c90367a96a98d07c45b2e10c2f3919fff91bf5a", size = 135180, upload-time = "2026-04-27T01:46:08.907Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/f1/d9/7fb5aa316bc299258e68c73ba3bddbc499654a07f151cba08f6153988714/pathspec-1.1.1-py3-none-any.whl", hash = "sha256:a00ce642f577bf7f473932318056212bc4f8bfdf53128c78bbd5af0b9b20b189", size = 57328, upload-time = "2026-04-27T01:46:07.06Z" },
]

[[package]]
name = "pluggy"
version = "1.7.0"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/bf/db/7fc19e6f2dc92a966727031389fc2e08b558f0f25eb7403c1119ad4713cd/pluggy-1.7.0.tar.gz", hash = "sha256:d1eaa46ebb595891b860ab086b4d09c8588af65ebd4361b8e8f4bb8920b90ba8", size = 123304, upload-time = "2026-10-15T09:50:58.343Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/40/9e/2b38731e0fc536806f16490e1a12d7f0dc2a1235aa8cc07bcc75416a7daa/pluggy-1.7.0-py3-none-any.whl", hash = "sha256:7dd7b0d8832ba3cb632c306926ded123429211b83641b35dc5c41ad2d34f9bec", size = 27082, upload-time = "2026-10-15T09:50:56.808Z" },
]

[[package]]
name = "pydantic"
version = "2.14.4"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "annotated-types" },
    { name = "pydantic-core" },
    { name = "typing-extensions" },
    { name = "typing-inspection" },
]
sdist = { url = "https://files.pythonhosted.org/packages/8e/25/3ec212432a6031b65f043eaca9c820ddf87c0d0aa330023e64f79fcb5db6/pydantic-2.14.4.tar.gz", hash = "sha256:7c19f1d46f8accf55a4617a6116e1ade64840870f397b846a2c53fb9019414ba", size = 927354, upload-time = "2026-11-19T12:57:39.767Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/8a/8c/824a686c4ba815ddb0722f9e66272088bccd4e1ae1d2f7015375e4a4fc7f/pydantic-2.14.4-py3-none-any.whl", hash = "sha256:653a2ad9f6d8858529c77c72717d0ea991d6c6837fe683246b2f4b2bbfc3fadc", size = 494865, upload-time = "2026-11-19T12:57:37.688Z" },
]

[[package]]
name = "pydantic-core"
version = "2.50.5"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "typing-extensions" },
]
sdist = { url = "https://files.pythonhosted.org/packages/fb/63/0ceb815a7762576027ce388544c573d440574f95afb1302a2496b96db548/pydantic_core-2.50.5.tar.gz", hash = "sha256:1e740886083ff95530d694e6a3f09ed914bcf92a496d16acd307c6c3484fc36d", size = 523285, upload-time = "2026-11-19T12:56:38.067Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/2e/ce/c79f87db419571137da902afa5cb16f7a981943bb9e0a520886fc4ed06e6/pydantic_core-2.50.5-cp312-cp312-macosx_10_12_x86_64.whl", hash = "sha256:24d23de96195ff9637e5940a7fbde3bea6a355b26fb5f491737dd803aa5d5a93", size = 2233897, upload-time = "2026-11-19T12:54:02.758Z" },
    { url = "https://files.pythonhosted.org/packages/9f/6f/4e172894c2a4ca3bacd6c5f823ea5576df25eafe7593ffeb3576895b92aa/pydantic_core-2.50.5-cp312-cp312-macosx_11_0_arm64.whl", hash = "sha256:a9bcf23628860d5a90cacdc188ee3b7d0547a38eb985214f03e7002a6ca0e558", size = 2111013, upload-time = "2026-11-19T12:54:04.084Z" },
    { url = "https://files.pythonhosted.org/packages/08/3f/80d4525a45660f1a8d9ccc33fbd81c5650e62857d75e008c2ac37c1b2717/pydantic_core-2.50.5-cp312-cp312-manylinux1_i686.manylinux_2_5_i686.whl", hash = "sha256:30988977d38909df645183a9869a9d12211485639ac4757de18585f0ccb6f3dc", size = 2262195, upload-time = "2026-11-19T12:54:05.347Z" },
    { url = "https://files.pythonhosted.org/packages/5d/55/02aacb1a5294a227e44dfba6ae921d1ffe3fd296fad6caceef3ec685d10f/pydantic_core-2.50.5-cp312-cp312-manylinux2014_aarch64.manylinux_2_17_aarch64.whl", hash = "sha256:07a62d44515d674d750cfd86b7ce1dd93111be870f378d7c27b37aeb78d0cb4a", size = 2131910, upload-time = "2026-11-19T12:54:06.821Z" },
    { url = "https://files.pythonhosted.org/packages/ed/5e/38190b580e1cd1c9264ccbf3ac6baeedf5b0459887abfdd9a44a0879b4d0/pydantic_core-2.50.5-cp312-cp312-manylinux2014_armv7l.manylinux_2_17_armv7l.whl", hash = "sha256:7dfc0431e94659ae8449303ca4fb1588dc1e00282d6636d00d72bb4bd6459b4d", size = 2198229, upload-time = "2026-11-19T12:54:08.316Z" },
    { url = "https://files.pythonhosted.org/packages/9a/ef/467df68c04913f359b8b388def9229c5a3df52aafa20bc185073e6e94d67/pydantic_core-2.50.5-cp312-cp312-manylinux2014_ppc64le.manylinux_2_17_ppc64le.whl", hash = "sha256:004c784d4642bd1112a9fa9a022543aa17793fd32004f7e903ee97df2086bad4", size = 2387400, upload-time = "2026-11-19T12:54:09.832Z" },
    { url = "https://files.pythonhosted.org/packages/a6/36/d7d90c0180f543904bea4b1c2a2464f3fe638d2fa570e001c391e22ce9d7/pydantic_core-2.50.5-cp312-cp312-manylinux2014_s390x.manylinux_2_17_s390x.whl", hash = "sha256:fa66340c6d3e08a276803812e7665312dfc75dd24eedfa8e09f18a0f8e3e0e8f", size = 2463534, upload-time = "2026-11-19T12:54:11.406Z" },
    { url = "https://files.pythonhosted.org/packages/be/5b/897bf2e3cc5f65dc01507d90323c13cab659c0432cc3c70b353e5be40f2f/pydantic_core-2.50.5-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl", hash = "sha256:470bbc2495367f60d3ca849a8039e4c164701d10637e7743f4427d92651bdb6d", size = 2264846, upload-time = "2026-11-19T12:54:13.244Z" },
    { url = "https://files.pythonhosted.org/packages/4a/85/2646b0e6f74805325dc8582fec6b5fecb289cd54515d25213e6c5b5aef1c/pydantic_core-2.50.5-cp312-cp312-manylinux_2_31_riscv64.whl", hash = "sha256:43a6eaee9eeac4a54f2ff6567e1b0ec51651b37a40d862cab2e6fd16109e6528", size = 2264716, upload-time = "2026-11-19T12:54:14.59Z" },
    { url = "https://files.pythonhosted.org/packages/c2/3d/dc7a1ceb248a04047e744b70b8f0d8b3b64eafdd49005b67c4e8447c1b4c/pydantic_core-2.50.5-cp312-cp312-musllinux_1_1_aarch64.whl", hash = "sha256:b66f2434c895652ac21c030d5a3a92c7811f0f9b98af41bf35be899c2d34aa4c", size = 2303511, upload-time = "2026-11-19T12:54:16.1Z" },
    { url = "https://files.pythonhosted.org/packages/de/93/8ab4188a5884e6aa8a632b80dbefc60872b1419ed3f69aeceeaa02907b88/pydantic_core-2.50.5-cp312-cp312-musllinux_1_1_armv7l.whl", hash = "sha256:2cb80e0323b31d4669c4d72a466d99c885e13deb06205aa079ea6594e7ad1ef8", size = 2474575, upload-time = "2026-11-19T12:54:17.379Z" },
    { url = "https://files.pythonhosted.org/packages/08/b6/697b1f2af3fc0ea26934dc269458d72ef2340797a9dbe60e79ca36a589f9/pydantic_core-2.50.5-cp312-cp312-musllinux_1_1_x86_64.whl", hash = "sha256:3cf575867ecaf89aca440e5a4253d2facf1ca37bab30a4e8c205ec611228126a", size = 2501161, upload-time = "2026-11-19T12:54:18.653Z" },
    { url = "https://files.pythonhosted.org/packages/dc/de/6c5e2096f2f76939f554bdb5ce0892ebaf3aa46e7261815204ae2ec37efe/pydantic_core-2.50.5-cp312-cp312-win32.whl", hash = "sha256:57d4350167130c9c136b7efa35e6e7ee9539779698755b01007834d32c7a1f7d", size = 2125052, upload-time = "2026-11-19T12:54:19.992Z" },
    { url = "https://files.pythonhosted.org/packages/65/9d/666343e8bf3c1540f82e3a7bd1d3a844746e6827889c9b0a68561795e933/pydantic_core-2.50.5-cp312-cp312-win_amd64.whl", hash = "sha256:baa107902f8e38011a5f79836d905eb6bfaac1d4b0bd09fc86509b711d0b09c8", size = 2269672, upload-time = "2026-11-19T12:54:21.23Z" },
    { url = "https://files.pythonhosted.org/packages/db/16/65761cc402edd31a37cf9e91975ea1b230af89f6baeb33d9ef6f01f9f14b/pydantic_core-2.50.5-cp312-cp312-win_arm64.whl", hash = "sha256:2d785ae9ff0ac485567f27f4fc53712268916e04be4a590160e5bf55b096225a", size = 2171863, upload-time = "2026-11-19T12:54:22.86Z" },
    { url = "https://files.pythonhosted.org/packages/28/f0/9d804817a9c0d599c43fbf20cf6e7e8c196c97962f85c4f63a58fe7c227b/pydantic_core-2.50.5-graalpy312-graalpy250_312_native-macosx_10_12_x86_64.whl", hash = "sha256:68334f281460fb2a85bbb9e2545438bf2fd2c9a166823a60b84541a3c8f2d2e0", size = 2216148, upload-time = "2026-11-19T12:56:12.439Z" },
    { url = "https://files.pythonhosted.org/packages/27/45/1cba006b06e017732c40960bce5bd7a17ec4fc6f49bea40435517e3124a4/pydantic_core-2.50.5-graalpy312-graalpy250_312_native-macosx_11_0_arm64.whl", hash = "sha256:851a78a30265bb203186fd0e19712c1a4431083eb5a1e1715f758a029cd8aa6e", size = 2053985, upload-time = "2026-11-19T12:56:13.736Z" },
    { url = "https://files.pythonhosted.org/packages/87/35/0ce9aae400887cfe1d2699f53542cf5ae25bb8ce6c26a84f1b007f653165/pydantic_core-2.50.5-graalpy312-graalpy250_312_native-manylinux2014_aarch64.manylinux_2_17_aarch64.whl", hash = "sha256:47f4d79fe4876feace216a5b2263c40d792476b4a6508c38d66a2facd3f1f4cc", size = 2125321, upload-time = "2026-11-19T12:56:14.973Z" },
    { url = "https://files.pythonhosted.org/packages/d4/d1/a720b66b4e13e0b5623370bd71b1e376a193d92e20e7dbef7748678c00df/pydantic_core-2.50.5-graalpy312-graalpy250_312_native-manylinux2014_x86_64.manylinux_2_17_x86_64.whl", hash = "sha256:98b92dad690e6578cc0b504eda53d53adaa4f34bd09c97a547a957e419544eb7", size = 2283625, upload-time = "2026-11-19T12:56:16.458Z" },
]

[[package]]
name = "pydantic-settings"
version = "2.16.3"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "pydantic" },
    { name = "python-dotenv" },
    { name = "typing-extensions" },
    { name = "typing-inspection" },
]
sdist = { url = "https://files.pythonhosted.org/packages/59/28/227c843eedd29bd78e132e5aafa420d83154b10465c312f9c21ff2eaf77d/pydantic_settings-2.16.3.tar.gz", hash = "sha256:10e36f616623ebb586c05ca3d3cd22927146869db413d4f14c20c514442a1337", size = 311716, upload-time = "2026-11-13T11:18:30.102Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/4c/26/3e68379ca313b6aa58e11fbd8b28d5c6f1b9f4428d70222ba021a76797ec/pydantic_settings-2.16.3-py3-none-any.whl", hash = "sha256:d1db16a2d34006323a1b42c0640898da58adfbad7ec30baaa9e2b18aafc08999", size = 82679, upload-time = "2026-11-13T11:18:28.73Z" },
]

[[package]]
name = "pygments"
version = "2.21.0"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/49/2e/ced460408999b33da6b31b0021b0f37d329e202d4169aeb164493778f25b/pygments-2.21.0.tar.gz", hash = "sha256:610ca751c9bc2492b38eb9a38a7fbc93edbbb2d7182edaf34e66ae493dee5c8c", size = 5005329, upload-time = "2026-08-17T08:02:48.824Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/71/46/17f022dd3e953bf20a04a028a21ec746d942f8d2af30fa0f124fa0e6a684/pygments-2.21.0-py3-none-any.whl", hash = "sha256:2363c69b61c4a97c838da3b130dcd6468f4848992b21a82f2a63ec34377137d9", size = 1250147, upload-time = "2026-08-17T08:02:44.912Z" },
]

[[package]]
name = "pytest"
version = "9.2.0"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "colorama", marker = "sys_platform == 'win32'" },
    { name = "iniconfig" },
    { name = "packaging" },
    { name = "pluggy" },
    { name = "pygments" },
]
sdist = { url = "https://files.pythonhosted.org/packages/79/42/bb4641652e58dedeac2ec51abc1f8cae4fee4ec63899a0999016229a0f2a/pytest-9.2.0.tar.gz", hash = "sha256:97c4f3b1f3c7414aa36465e09b8220f1d03627993bd51b1282e193753c80557b", size = 1797555, upload-time = "2026-10-27T21:30:20.728Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/51/39/1f5d8c8877a0fa327db959c19341d4be61660de1ab6b7391f9eb805bcd67/pytest-9.2.0-py3-none-any.whl", hash = "sha256:07acdcf88ec174f907dc01af70bf52d49b014bbab03faeeade31c96b18c2e588", size = 411776, upload-time = "2026-10-27T21:30:19.131Z" },
]

[[package]]
name = "pytest-asyncio"
version = "1.5.0"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "pytest" },
    { name = "typing-extensions" },
]
sdist = { url = "https://files.pythonhosted.org/packages/2c/de/80724f9b5b9eca1a654179cae6edc51aaa0a355a9834a736e2a188b91780/pytest_asyncio-1.5.0.tar.gz", hash = "sha256:92c8fa83ca419fd0d4bd6a34df6520dae435841d3733c319343249492adf37f7", size = 146227, upload-time = "2026-11-12T16:35:49.845Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/27/2d/e600d8f47597a803641704aba367c7266cd621f86561ec36da9888f160ec/pytest_asyncio-1.5.0-py3-none-any.whl", hash = "sha256:557f255ee03cc84f84a8d5f438bc9c6e0f714bf86970ae743c7ecb5a38d7e07d", size = 17215, upload-time = "2026-11-12T16:35:48.446Z" },
]

[[package]]
name = "python-dateutil"
version = "4.0.0"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "tzdata" },
]
sdist = { url = "https://files.pythonhosted.org/packages/18/39/b3927f3616f6223832f9b760e4208e8a7c7e1dea2b4d9ad7d32a5d214c3a/python_dateutil-4.0.0.tar.gz", hash = "sha256:d7295ff14fdc0f92f662100bfb6c551d160ca090f2939f1ec5b9794265c03f06", size = 250419, upload-time = "2026-11-01T07:02:42.426Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/2f/a9/52b89563d154433d79b51ed1eb4842bf7334cb2696891a7fe135618853d7/python_dateutil-4.0.0-py3-none-any.whl", hash = "sha256:a5e246f79eb80475e691bf93862cead98decd8a498cf53ba0516fcdc0f50dc1c", size = 92853, upload-time = "2026-11-01T07:02:40.797Z" },
]

[[package]]
name = "python-dotenv"
version = "1.2.4"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/74/26/2fbeedb218a787a5eea551c7532cac4e009f83d689dd2faa0d0353473f86/python_dotenv-1.2.4.tar.gz", hash = "sha256:f0d53e69935a851c0dcc78f3ab7aaccd8cabef0b92382b576b824212902873c0", size = 60824, upload-time = "2026-10-01T05:36:10Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/60/d1/38f3a3405989a89ac18390803e70c6ad7c7760da4f9b83cbeca0c44a0c72/python_dotenv-1.2.4-py3-none-any.whl", hash = "sha256:42269a8a5b3fd54ffa6f3d84b18abed50064717576b4ecf03dc4a55d8aa04fdc", size = 23266, upload-time = "2026-10-01T05:36:08.633Z" },
]

[[package]]
name = "pyyaml"
version = "6.0.4"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/76/b8/c0b780928e2fb1c87e9e375818c6f121da2398b071012d1747be300b83f4/pyyaml-6.0.4.tar.gz", hash = "sha256:e24bf71af8a432d7808fabff134d38dfe16d3cbb41f2873bb4b1e42422de0a1a", size = 136336, upload-time = "2026-11-20T23:37:05.977Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/86/df/5aec8a8c65e4c11fab31b55d53029d8013e5ccfcf409c20f8175e3e267c7/pyyaml-6.0.4-cp312-cp312-macosx_10_15_x86_64.whl", hash = "sha256:1088ad740f50c13178dad16fbc2fa1f634c791d42c7009fdb390e38e5b90b788", size = 187835, upload-time = "2026-11-20T23:35:00.829Z" },
    { url = "https://files.pythonhosted.org/packages/c7/30/efaabf2d135d11f32cbd4752f3b7df0d592894ee3ca252bbba013a7d5891/pyyaml-6.0.4-cp312-cp312-macosx_11_0_arm64.whl", hash = "sha256:4d30c2f186612bd2f9f07c08a4c96721af59cfc8da3ec7cb27dfa2834e8bb019", size = 179510, upload-time = "2026-11-20T23:35:01.826Z" },
    { url = "https://files.pythonhosted.org/packages/af/fb/d5ff6957db5c843151ff13196277bb8e20b2d5db2e2db3e8d051038d888b/pyyaml-6.0.4-cp312-cp312-manylinux2014_aarch64.manylinux_2_17_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:45e37dd647db9d67b757444c74060c064ace5fdaa08f42bf4fda3812275d423e", size = 814700, upload-time = "2026-11-20T23:35:02.923Z" },
    { url = "https://files.pythonhosted.org/packages/c4/de/569b907a281bbc49b934bcdad881486b7a476b011cf733f936ca85a8b37d/pyyaml-6.0.4-cp312-cp312-manylinux2014_s390x.manylinux_2_17_s390x.manylinux_2_28_s390x.whl", hash = "sha256:9e7ec9dc75cadd392fd687cc9b8ccf7dd59ada0a991e0d14ae0fad9ecdba00c3", size = 879806, upload-time = "2026-11-20T23:35:04.34Z" },
    { url = "https://files.pythonhosted.org/packages/94/80/1d27f7084b983b7cfd1fb35e65a38276d9eddfdcdabc0922bb26cf9521bc/pyyaml-6.0.4-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl", hash = "sha256:93bfb2459195406a518e2f487a9bbf01df240175f31e06f5a252ac6734c7bbf0", size = 849249, upload-time = "2026-11-20T23:35:05.457Z" },
    { url = "https://files.pythonhosted.org/packages/53/37/9b49dff68570bedf27a05ff447e9a281d75bbdfa4d08dc1ee100a844c612/pyyaml-6.0.4-cp312-cp312-musllinux_1_2_aarch64.whl", hash = "sha256:84e97378010f3da8daf673b82d39ed638098d236a1b760d61c0c1348a642bd70", size = 799796, upload-time = "2026-11-20T23:35:06.566Z" },
    { url = "https://files.pythonhosted.org/packages/05/bb/f7df529541b98113bea84129a78f93c3889acb08385ca25f9786823dce67/pyyaml-6.0.4-cp312-cp312-musllinux_1_2_x86_64.whl", hash = "sha256:f5c410f9e2ffc9286279a46f2e8c107edaf3b1123510af59c828a9c15b23c9db", size = 825424, upload-time = "2026-11-20T23:35:07.783Z" },
    { url = "https://files.pythonhosted.org/packages/44/00/fc5d40087cc55bf3d7bb5ef55cc3e6513e6946afe33a188680fe1d846eb0/pyyaml-6.0.4-cp312-cp312-win32.whl", hash = "sha256:60e9da2772e259307650e03c24f50e3bc2d9fa5ed1ba44c47582e13b0e7708d1", size = 140667, upload-time = "2026-11-20T23:35:08.846Z" },
    { url = "https://files.pythonhosted.org/packages/a3/95/307a6ceafbad9a08300743d19329c31726224e583e05c4fe5358522ba283/pyyaml-6.0.4-cp312-cp312-win_amd64.whl", hash = "sha256:131d11bd9b60d705a6388366d77ed67850995a4d2be85fe149785a257c17e531", size = 154452, upload-time = "2026-11-20T23:35:09.792Z" },
    { url = "https://files.pythonhosted.org/packages/62/81/15c300b14cca818cb9ee27d8cb61cc124229d04f4f7f7bc4e3fca8e2e8d8/pyyaml-6.0.4-cp312-cp312-win_arm64.whl", hash = "sha256:69380d4bae12aab2a2c9532deff6a2841bc9fda47c333691bd2368b696301768", size = 147167, upload-time = "2026-11-20T23:35:10.763Z" },
]

[[package]]
name = "referencing"
version = "0.37.0"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "attrs" },
    { name = "rpds-py" },
    { name = "typing-extensions" },
]
sdist = { url = "https://files.pythonhosted.org/packages/22/f5/df4e9027acead3ecc63e50fe1e36aca1523e1719559c499951bb4b53188f/referencing-0.37.0.tar.gz", hash = "sha256:44aefc3142c5b842538163acb373e24cce6632bd54bdb01b21ad5863489f50d8", size = 78036, upload-time = "2025-10-13T15:30:48.871Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/2c/58/ca301544e1fa93ed4f80d724bf5b194f6e4b945841c5bfd555878eea9fcb/referencing-0.37.0-py3-none-any.whl", hash = "sha256:381329a9f99628c9069361716891d34ad94af76e461dcb0335825aecc7692231", size = 26766, upload-time = "2025-10-13T15:30:47.625Z" },
]

[[package]]
name = "rfc3339-validator"
version = "0.1.4"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "six" },
]
sdist = { url = "https://files.pythonhosted.org/packages/28/ea/a9387748e2d111c3c2b275ba970b735e04e15cdb1eb30693b6b5708c4dbd/rfc3339_validator-0.1.4.tar.gz", hash = "sha256:138a2abdf93304ad60530167e51d2dfb9549521a836871b88d7f4695d0022f6b", size = 5513, upload-time = "2021-05-12T16:37:54.178Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/7b/44/4e421b96b67b2daff264473f7465db72fbdf36a07e05494f50300cc7b0c6/rfc3339_validator-0.1.4-py2.py3-none-any.whl", hash = "sha256:24f6ec1eda14ef823da9e36ec7113124b39c04d50a4d3d3a3c2859577e7791fa", size = 3490, upload-time = "2021-05-12T16:37:52.536Z" },
]

[[package]]
name = "rfc3986-validator"
version = "0.1.1"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/da/88/f270de456dd7d11dcc808abfa291ecdd3f45ff44e3b549ffa01b126464d0/rfc3986_validator-0.1.1.tar.gz", hash = "sha256:3d44bde7921b3b9ec3ae4e3adca370438eccebc676456449b145d533b240d055", size = 6760, upload-time = "2019-10-28T16:00:19.144Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/9e/51/17023c0f8f1869d8806b979a2bffa3f861f26a3f1a66b094288323fba52f/rfc3986_validator-0.1.1-py2.py3-none-any.whl", hash = "sha256:2f235c432ef459970b4306369336b9d5dbdda31b510ca1e327636e01f528bfa9", size = 4242, upload-time = "2019-10-28T16:00:13.976Z" },
]

[[package]]
name = "rfc3987-syntax"
version = "1.1.0"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "lark" },
]
sdist = { url = "https://files.pythonhosted.org/packages/2c/06/37c1a5557acf449e8e406a830a05bf885ac47d33270aec454ef78675008d/rfc3987_syntax-1.1.0.tar.gz", hash = "sha256:717a62cbf33cffdd16dfa3a497d81ce48a660ea691b1ddd7be710c22f00b4a0d", size = 14239, upload-time = "2025-07-18T01:05:05.015Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/7e/71/44ce230e1b7fadd372515a97e32a83011f906ddded8d03e3c6aafbdedbb7/rfc3987_syntax-1.1.0-py3-none-any.whl", hash = "sha256:6c3d97604e4c5ce9f714898e05401a0445a641cfa276432b0a648c80856f6a3f", size = 8046, upload-time = "2025-07-18T01:05:03.843Z" },
]

[[package]]
name = "rpds-py"
version = "2026.9.1"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/42/68/3bd46b8a5e01d3c2ebdf9c5e9497912e3fe0cde02bac21a7130ca866e403/rpds_py-2026.9.1.tar.gz", hash = "sha256:4793ef7f78268b124b73fa933440f01d258bbae01de9fa53e9080c9ab0425a12", size = 63948, upload-time = "2026-10-04T16:32:36.469Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/5d/34/a828586ea3329fbb50895b50e9cf98ca3d924a9f41a0b26d443bff1b3794/rpds_py-2026.9.1-cp312-cp312-macosx_10_12_x86_64.whl", hash = "sha256:50906f5aea24b5a865cbd0a589698288631d9f3a54c3a937c83aefa95a0d14af", size = 346822, upload-time = "2026-10-04T16:29:16.258Z" },
    { url = "https://files.pythonhosted.org/packages/90/81/ac6a0d064982251856ce009c9e1dd51a34110b3c055aa7d1aad18b4899a3/rpds_py-2026.9.1-cp312-cp312-macosx_11_0_arm64.whl", hash = "sha256:e21c1429e205828ea886a2293a4a2c8e01f4c25d9893ca330e97a6cf73f52e7b", size = 341380, upload-time = "2026-10-04T16:29:17.706Z" },
    { url = "https://files.pythonhosted.org/packages/42/ff/bf7d54f362748fd6a49277b9d6531c394074110fedf50ad791ec59133fbb/rpds_py-2026.9.1-cp312-cp312-manylinux_2_17_aarch64.manylinux2014_aarch64.whl", hash = "sha256:2693b2728bbcc48d09a981a356954b0c47c53ff25b545856f28a889ea619f69a", size = 373053, upload-time = "2026-10-04T16:29:19.063Z" },
    { url = "https://files.pythonhosted.org/packages/60/de/74b0ccdbbd28687b9b5fdb34c1cabed88352182facaced9d6f5486b8b9ed/rpds_py-2026.9.1-cp312-cp312-manylinux_2_17_armv7l.manylinux2014_armv7l.whl", hash = "sha256:8601470267d938bcb7f3ab1a336100af51a4fd5b6ed030ef52461bb3ef5e7e07", size = 377742, upload-time = "2026-10-04T16:29:20.543Z" },
    { url = "https://files.pythonhosted.org/packages/c2/6d/b979775a3057b2a5c26d75ecbff60a20a24ef081db6dd76836fca3f20247/rpds_py-2026.9.1-cp312-cp312-manylinux_2_17_ppc64le.manylinux2014_ppc64le.whl", hash = "sha256:3890a6aa36e6baa53d5258a2a25d3ef8b37ad165a6ab27a892d7c3e3a432cd69", size = 487289, upload-time = "2026-10-04T16:29:21.958Z" },
    { url = "https://files.pythonhosted.org/packages/1d/5d/7c34734ce3ece943d9d6ee0122a74a21bbc75b47acb5b7053c83f6efb1ed/rpds_py-2026.9.1-cp312-cp312-manylinux_2_17_s390x.manylinux2014_s390x.whl", hash = "sha256:6b5b393eda5ea42cca1c1a6665f2a4882b4fd5d1777e41ce0545a107fb008c9d", size = 390710, upload-time = "2026-10-04T16:29:23.378Z" },
    { url = "https://files.pythonhosted.org/packages/1d/6d/b26eb1e75395925b3a142ed351cbed2ec8212f5c9d937aee3df32c701baa/rpds_py-2026.9.1-cp312-cp312-manylinux_2_17_x86_64.manylinux2014_x86_64.whl", hash = "sha256:addeda51556dac7c1a2f14cda62db8b621cd12afba3091d03a96c72932387eab", size = 371261, upload-time = "2026-10-04T16:29:25.1Z" },
    { url = "https://files.pythonhosted.org/packages/7c/98/b2fdfe10301a9e27af21e634337fbba7baac0bc17fe44619a17c26bba2cb/rpds_py-2026.9.1-cp312-cp312-manylinux_2_31_riscv64.whl", hash = "sha256:d9edf30457d74eebfd76b045535e36f1cd89062566a128a0db2145ca042d787e", size = 376075, upload-time = "2026-10-04T16:29:26.748Z" },
    { url = "https://files.pythonhosted.org/packages/c5/b1/c4b8d954e49c3c69cf8063c0c9e0919c99f3d2cecc46311606a1cbe835dc/rpds_py-2026.9.1-cp312-cp312-manylinux_2_5_i686.manylinux1_i686.whl", hash = "sha256:815d26356930846a40c7bc1366e7b1b0320ab8a063e66c11298a208bed0fd237", size = 399358, upload-time = "2026-10-04T16:29:28.282Z" },
    { url = "https://files.pythonhosted.org/packages/b3/59/9559a7293c97dff0cbb293efffbd36644103883ecc27741af8ef90c84ca8/rpds_py-2026.9.1-cp312-cp312-musllinux_1_2_aarch64.whl", hash = "sha256:3b5a6f40f0a1486b4b36c888123afc67acdbd9f33235927acf5ff295429a0ba3", size = 550267, upload-time = "2026-10-04T16:29:29.851Z" },
    { url = "https://files.pythonhosted.org/packages/6c/9d/6dc60e49511de4c8b00e74f9c1d43aed4d27f712cdb1ade92f2c199cbf64/rpds_py-2026.9.1-cp312-cp312-musllinux_1_2_i686.whl", hash = "sha256:b5b8b0753718d258fd454283fbd57e14545d3b40583fa672e27cb4f987626bcc", size = 614018, upload-time = "2026-10-04T16:29:31.54Z" },
    { url = "https://files.pythonhosted.org/packages/fb/bc/92a4ecf27301b886232a413360f6b348a81d55ffef654f2ebda5970ebc3d/rpds_py-2026.9.1-cp312-cp312-musllinux_1_2_x86_64.whl", hash = "sha256:46d80bc76b51a6c24f9944368c28d38b8bcbcea1da4f2f8d3ebc31a67e8c6ec6", size = 578509, upload-time = "2026-10-04T16:29:33.01Z" },
    { url = "https://files.pythonhosted.org/packages/08/53/efb97f2e6589b7ab8394385a73870e0b2ab2a195281c117b21fd6d7d4855/rpds_py-2026.9.1-cp312-cp312-win32.whl", hash = "sha256:befc2d6a953e563f8a7bfd87a42c22ebf8a3e980dcb7b6a4d17b70b0e914e8a3", size = 205401, upload-time = "2026-10-04T16:29:34.451Z" },
    { url = "https://files.pythonhosted.org/packages/1c/84/1700cc748d0eaa747486e4e82882d2575224e6e9a3148df583058850c629/rpds_py-2026.9.1-cp312-cp312-win_amd64.whl", hash = "sha256:5ce8943f79c2210f7abcc28e86367b03b28d95027fd01c46d2472373ae70c86f", size = 222923, upload-time = "2026-10-04T16:29:35.709Z" },
    { url = "https://files.pythonhosted.org/packages/c3/89/0302215373c2f8b4408b0fdfee955368cc378a98ff59508d47a7e0dc2dbf/rpds_py-2026.9.1-cp312-cp312-win_arm64.whl", hash = "sha256:501909f2e4a1e2dee528ef766fe3c469060ebc17e54a8383d404ba07a81a6f02", size = 218415, upload-time = "2026-10-04T16:29:37.263Z" },
    { url = "https://files.pythonhosted.org/packages/a3/90/a9ba81408369d34c1aca73319c15adc91ed45c1d21e9e8ee4832ffb7fe0b/rpds_py-2026.9.1-pp312-pypy312_pp73-manylinux_2_17_aarch64.manylinux2014_aarch64.whl", hash = "sha256:6cdc537c8633d7fd92a82e2e0d2ab74320a3f63d5e59fb9cf08711e08fe151c4", size = 381109, upload-time = "2026-10-04T16:32:08.994Z" },
    { url = "https://files.pythonhosted.org/packages/b3/44/5192a0bed94cec86bd2a5e1cc5a1bb8f7eec3aec907eacd2deb13e87e326/rpds_py-2026.9.1-pp312-pypy312_pp73-manylinux_2_17_armv7l.manylinux2014_armv7l.whl", hash = "sha256:10e208f2425d973938afcd56e28a7c4be32e27b6a60b5d381f49fb9d8acf9759", size = 388222, upload-time = "2026-10-04T16:32:11.321Z" },
    { url = "https://files.pythonhosted.org/packages/92/cd/5356549711448f18b52f7a11ffbe90f1228774996fbf3c6cd1b18d22abaf/rpds_py-2026.9.1-pp312-pypy312_pp73-manylinux_2_17_ppc64le.manylinux2014_ppc64le.whl", hash = "sha256:6c0dbbcc19735fe5f8b0a54c07659d154a9e69f47e15d0a6ab7299215daf62cb", size = 500384, upload-time = "2026-10-04T16:32:13.478Z" },
    { url = "https://files.pythonhosted.org/packages/7a/88/ddda9d28adfe33119c75b2e733d4ba7e326f41d7e1b1093951771768ca48/rpds_py-2026.9.1-pp312-pypy312_pp73-manylinux_2_17_s390x.manylinux2014_s390x.whl", hash = "sha256:684fd492fff4fead00587544e059be2bbcb6f93454f21fa2a91b66fc7508be82", size = 401661, upload-time = "2026-10-04T16:32:15.653Z" },
    { url = "https://files.pythonhosted.org/packages/32/c3/bb59ba16a6b4a57995d15b8c04c00f28df3b938c4dcdde48fbe0f73edb0c/rpds_py-2026.9.1-pp312-pypy312_pp73-manylinux_2_17_x86_64.manylinux2014_x86_64.whl", hash = "sha256:d1028417bb44037eb3069c1009bd7b7277212876cda22fbe565b0bca9fab6d2c", size = 380748, upload-time = "2026-10-04T16:32:17.727Z" },
    { url = "https://files.pythonhosted.org/packages/f5/b8/0580faa1c5a32ddc160130dd7ae54d2d007272a89a40a6b5db3e50f9f585/rpds_py-2026.9.1-pp312-pypy312_pp73-manylinux_2_31_riscv64.whl", hash = "sha256:492e5e428cbe126221611f47e068f01660352feec4ad18bc0f5ea9b2ae88fb14", size = 385731, upload-time = "2026-10-04T16:32:19.855Z" },
    { url = "https://files.pythonhosted.org/packages/bf/70/f73564642bbe3322c7eeef2c2f258cf040b71c41a430b532e59d04a1b838/rpds_py-2026.9.1-pp312-pypy312_pp73-manylinux_2_5_i686.manylinux1_i686.whl", hash = "sha256:88b5268892fde430d5531f95bc560b6efbbd67c929662c586afd729a96e7461c", size = 412131, upload-time = "2026-10-04T16:32:22.285Z" },
    { url = "https://files.pythonhosted.org/packages/8c/5d/17fff2e1f8f68721a2afb5cb48f7e442c751bb6b4883157c5abaf618cd08/rpds_py-2026.9.1-pp312-pypy312_pp73-musllinux_1_2_aarch64.whl", hash = "sha256:01445c8d194aa032a08e944f16567672da1c62dbdbefd8b6d0693032e290cf68", size = 558193, upload-time = "2026-10-04T16:32:24.4Z" },
    { url = "https://files.pythonhosted.org/packages/2a/d0/869ab6fb08531f97aae4a780b4d61b4190d8aef48fe054ee28bcf7114466/rpds_py-2026.9.1-pp312-pypy312_pp73-musllinux_1_2_i686.whl", hash = "sha256:eef6a03b0b6d08d0835ccfa8ec8d1bc70525e3801387567137b50c557695e6da", size = 622448, upload-time = "2026-10-04T16:32:26.844Z" },
    { url = "https://files.pythonhosted.org/packages/ba/a5/9672e532fe02cd3b92c78cfd8743abca939d96853006c63835009a1ecb6f/rpds_py-2026.9.1-pp312-pypy312_pp73-musllinux_1_2_x86_64.whl", hash = "sha256:6b9bf3135b4ad5981df9a73d71a35272d650a2985ae9c2746357b24d59de2448", size = 591126, upload-time = "2026-10-04T16:32:29.274Z" },
    { url = "https://files.pythonhosted.org/packages/80/ef/3a9f8e4279c7920af561deed4cb7ebebed2794a8f608cf404d5eef14a105/rpds_py-2026.9.1-pp312-pypy312_pp80-macosx_10_12_x86_64.whl", hash = "sha256:56c6952a9b15047466d0c2347c446a761d4527f89976156341e68f0ce5cc08b0", size = 357108, upload-time = "2026-10-04T16:32:31.641Z" },
    { url = "https://files.pythonhosted.org/packages/b7/55/4b2fa381a583760aea5c92841e4e928a358e1c6511b129219e9c2826a226/rpds_py-2026.9.1-pp312-pypy312_pp80-macosx_11_0_arm64.whl", hash = "sha256:b242c27c8f836305a4a72df9cdd564386ac57b807bd252a063223331c9316b37", size = 346877, upload-time = "2026-10-04T16:32:34.061Z" },
]

[[package]]
name = "ruff"
version = "0.17.6"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/df/8e/6929d337aa5380aafc7355f3149f3ccfe55cba5fdd34a045697ebaceb5a0/ruff-0.17.6.tar.gz", hash = "sha256:2b04276561331300325040bdca21460770029ec574d4c479099e39e8ad1ed43c", size = 5374388, upload-time = "2026-11-19T15:56:27.106Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/12/5d/38ef6310c22cacb094e9ae0ff7964062e04ffeecb45ee296894c2b1acc54/ruff-0.17.6-py3-none-linux_armv6l.whl", hash = "sha256:084d9c8f5ec718e7eba007dba339e7cb4f7571d2f267558ae080bf428fb6a69b", size = 10174693, upload-time = "2026-11-19T15:55:52.414Z" },
    { url = "https://files.pythonhosted.org/packages/a2/ed/fd35261049920a4888ef7c787a5c27089502077a4910f6ca8f1213157d6d/ruff-0.17.6-py3-none-macosx_10_12_x86_64.whl", hash = "sha256:9d44ef2140402043fd6f689ef541858b80883a8b0a02e38539ef0614ebe57d0c", size = 10221650, upload-time = "2026-11-19T15:55:54.962Z" },
    { url = "https://files.pythonhosted.org/packages/ba/d4/c31391b36c729cd9fafa65b7a52a58850b99afb2b65da6be4263a53302f2/ruff-0.17.6-py3-none-macosx_11_0_arm64.whl", hash = "sha256:9fbddc08577592e283c265d865e0182de6e33db185494db7b06290d989d888e5", size = 9580986, upload-time = "2026-11-19T15:55:57.391Z" },
    { url = "https://files.pythonhosted.org/packages/eb/11/f3032684dcb3a676d7924545153d76fb56f76753e038f2ea650b99c71bdf/ruff-0.17.6-py3-none-manylinux_2_17_aarch64.manylinux2014_aarch64.whl", hash = "sha256:435241c61af5909a022f76219d3d1bf24730dc1bf0acabb5ddf4b569ab3cbb30", size = 10271368, upload-time = "2026-11-19T15:55:59.654Z" },
    { url = "https://files.pythonhosted.org/packages/08/30/c1e024eeb5bae99ae78c6b896ed108f64c9c845a03b56eaeff098e99b6e6/ruff-0.17.6-py3-none-manylinux_2_17_armv7l.manylinux2014_armv7l.whl", hash = "sha256:d006bbb2945edb17b0ce6a0c1b5f5a8d81ba11dbac294a0a925effa22ce34feb", size = 9981564, upload-time = "2026-11-19T15:56:01.807Z" },
    { url = "https://files.pythonhosted.org/packages/7d/a5/da3e0c2d4bf02b3ca6c1d7fa4bb04d0081e340b1dd03c4f83b1bec3e15c1/ruff-0.17.6-py3-none-manylinux_2_17_i686.manylinux2014_i686.whl", hash = "sha256:fd661702202a89c00a4c9d0339008805fa5876bfa1c57e165495c2e62230dfbf", size = 10641991, upload-time = "2026-11-19T15:56:03.981Z" },
    { url = "https://files.pythonhosted.org/packages/4d/c1/6d7f981e86201c9db457cca99fd2c09b77574ebab37dff3e9239b218603c/ruff-0.17.6-py3-none-manylinux_2_17_ppc64le.manylinux2014_ppc64le.whl", hash = "sha256:6a12c50a33936dc00db2be21ba25fb168a8b95c55eda2a3ac85005af69885e4b", size = 11403484, upload-time = "2026-11-19T15:56:05.778Z" },
    { url = "https://files.pythonhosted.org/packages/c3/92/8182f07b94998541d5f8f38f53da465aa28062afce24ecc398f45bfc62f1/ruff-0.17.6-py3-none-manylinux_2_17_s390x.manylinux2014_s390x.whl", hash = "sha256:b5aba93b3db4b70c5697e4fee6e0d5b9c8452a9a3a03679611cadc25915a2173", size = 10892316, upload-time = "2026-11-19T15:56:08.016Z" },
    { url = "https://files.pythonhosted.org/packages/be/48/3df7d81249fd69ee6a49519b149fb5d11e13118fd7d0e8d65329a237087b/ruff-0.17.6-py3-none-manylinux_2_17_x86_64.manylinux2014_x86_64.whl", hash = "sha256:aa3b08254a732acba246891089a152c47c5733dc36b8ecb76ce8602f8326e5e4", size = 10645279, upload-time = "2026-11-19T15:56:09.785Z" },
    { url = "https://files.pythonhosted.org/packages/71/80/4d232281544345d7beb98d1d32c24dae804ed360780a6f7753738b81225e/ruff-0.17.6-py3-none-manylinux_2_31_riscv64.whl", hash = "sha256:0692088e6b33455572fb18465e891b443f196e98dc1986825685c77ff6f4c5ac", size = 10534501, upload-time = "2026-11-19T15:56:11.718Z" },
    { url = "https://files.pythonhosted.org/packages/98/0a/b477f075a4a94eb541bf1c759a3e72b2a3d6390af7a13a5be0887229f67c/ruff-0.17.6-py3-none-musllinux_1_2_aarch64.whl", hash = "sha256:fb589e032806bb942e4fb526f30b80a1a64112147ed9f1d38cc3de2e255b6f45", size = 10136036, upload-time = "2026-11-19T15:56:13.779Z" },
    { url = "https://files.pythonhosted.org/packages/f1/d8/cf32fbfeb1fcda1470fb5c3bee50c69ee6bca257d487ec1eb17a0387edb4/ruff-0.17.6-py3-none-musllinux_1_2_armv7l.whl", hash = "sha256:1939b3d701c7b6981b7cf93473de5bf88b129b9ba84efaed5154cc517c44634d", size = 9969640, upload-time = "2026-11-19T15:56:15.738Z" },
    { url = "https://files.pythonhosted.org/packages/a7/22/bb9f9752f7fcdfdc8b9c51576cc142bb377ade745290e35085173963c7be/ruff-0.17.6-py3-none-musllinux_1_2_i686.whl", hash = "sha256:1a0bea6aa1216e0ec4cd35d3dbccec0d772a7c2aad28ec9c6e82571dff2c20b0", size = 10389427, upload-time = "2026-11-19T15:56:17.617Z" },
    { url = "https://files.pythonhosted.org/packages/81/c7/e09d220818ab146b736d62e0676dad215215d7de0884bbdad9fa075dc7d2/ruff-0.17.6-py3-none-musllinux_1_2_x86_64.whl", hash = "sha256:3db61f5015600543a581b07fa7f6f64afa0eeedefe16034cadd88c4074087582", size = 10760296, upload-time = "2026-11-19T15:56:19.463Z" },
    { url = "https://files.pythonhosted.org/packages/2e/09/28329441dfa2c463e2d377a69d4ebbe4d51665e9dbd49fb421f3bc80d775/ruff-0.17.6-py3-none-win32.whl", hash = "sha256:c2f4af6670b7a0501904e881bb3f1f24bd0d964dec1eedbd85f0eb73786e1128", size = 9966266, upload-time = "2026-11-19T15:56:21.581Z" },
    { url = "https://files.pythonhosted.org/packages/4b/9d/18ba9730addfc7554c70d6f171fb8dc2c08e774d9fb2b98e7946ef845c59/ruff-0.17.6-py3-none-win_amd64.whl", hash = "sha256:9cd2fd9923e9806b8b6b67a3469e2258e84bd4d21e45d5a1a690afdfb9c8e57d", size = 10365847, upload-time = "2026-11-19T15:56:23.582Z" },
    { url = "https://files.pythonhosted.org/packages/70/8a/59c33e2a64a4f9672f7f842a0dc522915cfbbaffd13d37d0cec57d1c5c5d/ruff-0.17.6-py3-none-win_arm64.whl", hash = "sha256:d8b14e1473dc86ab9069cf7a2ba5041dc012f59110201844ed04cfddf07055a0", size = 9926224, upload-time = "2026-11-19T15:56:25.269Z" },
]

[[package]]
name = "six"
version = "1.17.0"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/94/e7/b2c673351809dca68a0e064b6af791aa332cf192da575fd474ed7d6f16a2/six-1.17.0.tar.gz", hash = "sha256:ff70335d468e7eb6ec65b95b99d3a2836546063f63acc5171de367e834932a81", size = 34031, upload-time = "2024-12-04T17:35:28.174Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/b7/ce/149a00dd41f10bc29e5921b496af8b574d8413afcd5e30dfa0ed46c2cc5e/six-1.17.0-py2.py3-none-any.whl", hash = "sha256:4721f391ed90541fddacab5acf947aa0d3dc7d27b2e1e8eda2be8970586c3274", size = 11050, upload-time = "2024-12-04T17:35:26.475Z" },
]

[[package]]
name = "sqlalchemy"
version = "2.1.9"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "typing-extensions" },
]
sdist = { url = "https://files.pythonhosted.org/packages/3f/69/b87a540f6888ebc1f63a6e6138e8dc0827331a9be7c5eb15e3bd40a76281/sqlalchemy-2.1.9.tar.gz", hash = "sha256:d700a8b2edfb26282a470333d6bc4a454c4acda4d201a3bea7b72fa76c217d28", size = 10657094, upload-time = "2026-11-16T21:01:00.284Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/09/9f/b737dd4d32244ceb00d9e37faba481a6c3901a74e62db9d50c146cf809a0/sqlalchemy-2.1.9-cp312-cp312-macosx_11_0_arm64.whl", hash = "sha256:b142698c27f862694f0d37c17d7e90064f3bbc7606185ce30e58bf347c356fb8", size = 2484722, upload-time = "2026-11-16T21:16:38.251Z" },
    { url = "https://files.pythonhosted.org/packages/e5/d3/58f7ef0df1e15b2aa6d49df3059c77761cf67e9d2ded693096ac5906fd7e/sqlalchemy-2.1.9-cp312-cp312-manylinux2014_aarch64.manylinux_2_17_aarch64.manylinux_2_28_aarch64.whl", hash = "sha256:43f06bc438916c29b1eb7b16b4041a4112fb6b88dd90489b48aff5126ecd2fcf", size = 4700635, upload-time = "2026-11-16T21:13:44.174Z" },
    { url = "https://files.pythonhosted.org/packages/6d/87/83ee27f8d47ad9b4aacc2cde7bdcd80115f6aba5d1b3c51b7bce9ff099c3/sqlalchemy-2.1.9-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.manylinux_2_28_x86_64.whl", hash = "sha256:fcff5267a11d865efaff9ffc37ba3c8eab775bb4f4880a957c13dd7e63df5469", size = 4747542, upload-time = "2026-11-16T21:32:09.062Z" },
    { url = "https://files.pythonhosted.org/packages/81/ff/aeefb7f40a84283e476b0168dd867912a85fcb3b604c1c7a3a7ef96f11d8/sqlalchemy-2.1.9-cp312-cp312-manylinux_2_31_riscv64.manylinux_2_39_riscv64.whl", hash = "sha256:1067003a2ae897c38600a54cb0ed9672780705c96d2002599844c782a87388f9", size = 4400182, upload-time = "2026-11-16T21:48:02.112Z" },
    { url = "https://files.pythonhosted.org/packages/19/dd/3e7e40b7a1256dc0c66a3c4dd33531dd7fd66dd9cc88e4484d36e557daf1/sqlalchemy-2.1.9-cp312-cp312-musllinux_1_2_aarch64.whl", hash = "sha256:3df67abfb222f9865fe529b987458e4cc20f546dab8f0110db22ca7782538ce4", size = 4623683, upload-time = "2026-11-16T21:13:45.87Z" },
    { url = "https://files.pythonhosted.org/packages/60/92/ddabea780837f6291189327c1e3f1a5157b9223f49bb4ca45c3d15318428/sqlalchemy-2.1.9-cp312-cp312-musllinux_1_2_riscv64.whl", hash = "sha256:c752098e3c5d8b452628dd87868d4232ac2e1eb893d413a3dcb951dfc44e43c7", size = 4392245, upload-time = "2026-11-16T21:48:03.902Z" },
    { url = "https://files.pythonhosted.org/packages/8b/d9/7109d63dd62d0a7d6862884cee969897af0989a53e0504cd092e9b4d8d1b/sqlalchemy-2.1.9-cp312-cp312-musllinux_1_2_x86_64.whl", hash = "sha256:3c05f8823fa9e1d09f8c3751adb26c830b3416726210a0e9242b6638c2bdd3dd", size = 4694961, upload-time = "2026-11-16T21:32:11.699Z" },
    { url = "https://files.pythonhosted.org/packages/9b/00/1cfdf09244a04e1adc678a698221fce7f62547407075beb2cad6b80a1ae4/sqlalchemy-2.1.9-cp312-cp312-win32.whl", hash = "sha256:5ce2535f442a5aa018c3be5a5dc7521d4a23f712e0caba17b621339901771042", size = 2394795, upload-time = "2026-11-16T21:18:19.16Z" },
    { url = "https://files.pythonhosted.org/packages/56/cf/5aeba3a21cd38c3395b1f1b5a8d09f4facffc0e039d599a12d191950f693/sqlalchemy-2.1.9-cp312-cp312-win_amd64.whl", hash = "sha256:c75ef03c2ad895480748a081a968314e5e6f1f6a48b3cc65c6d664fdfc5110e8", size = 2447652, upload-time = "2026-11-16T21:18:20.572Z" },
    { url = "https://files.pythonhosted.org/packages/7e/d3/aac5468e5a608d6bde10bb10884010f53d3097d1638ddbdcec0591f8517b/sqlalchemy-2.1.9-cp312-cp312-win_arm64.whl", hash = "sha256:ec9224840e51d03d28ec1e55a01b01b114fa44c0e113deab6d46fb39492e8523", size = 2412094, upload-time = "2026-11-16T21:53:35.75Z" },
    { url = "https://files.pythonhosted.org/packages/7a/ee/9926603a1f7e88b41bc0d1e068e889fc84981553fb4e6037426d6b174da3/sqlalchemy-2.1.9-py3-none-any.whl", hash = "sha256:449fed5c2caa3b278cc57499d09db001fb3f28dc7f18affc48142aee4dcc0cdf", size = 2071860, upload-time = "2026-11-16T21:16:28.413Z" },
]

[package.optional-dependencies]
asyncio = [
    { name = "greenlet" },
]

[[package]]
name = "starlette"
version = "1.10.0"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "anyio" },
    { name = "typing-extensions" },
]
sdist = { url = "https://files.pythonhosted.org/packages/48/bb/3d8757f21e9a53d9035c9eb039a777047139a16bfdbedfc7a58241c3d914/starlette-1.10.0.tar.gz", hash = "sha256:b8399098d4c1e3522734f7235dc79b1fc967f96cf139c81e0fa30479e0685f9b", size = 2734356, upload-time = "2026-10-24T15:04:12.342Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/88/2e/947cfe02def9371c07cd5bf5b6b61c829e9aecb9904db02a66cfafbc1eec/starlette-1.10.0-py3-none-any.whl", hash = "sha256:478c0ab3b4ced6e82719849c118fa406f0278a3499c1a898cd15cd31bdc38ce4", size = 80571, upload-time = "2026-10-24T15:04:10.371Z" },
]

[[package]]
name = "types-jsonschema"
version = "4.26.0.20261006"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "referencing" },
]
sdist = { url = "https://files.pythonhosted.org/packages/29/d2/1f742605f5a6d39f993134885b8de41c98af606871d3ebddaf3e776bd1eb/types_jsonschema-4.26.0.20261006.tar.gz", hash = "sha256:3eb7db61b6819d40addfdaac7173e749071a7d4a9a4394f0c844598ec84b2500", size = 16843, upload-time = "2026-10-06T08:16:07.318Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/8b/a0/4f2e3c0dc3d5cad958006f2e0307065cc8fe4fbf0393ff0b69d55ee9bbe5/types_jsonschema-4.26.0.20261006-py3-none-any.whl", hash = "sha256:29301f4e65e3928540cdf5e23ad716e38bb0c0b416a48dada213edd3d70206ec", size = 16113, upload-time = "2026-10-06T08:16:06.355Z" },
]

[[package]]
name = "types-pyyaml"
version = "6.0.12.20261122"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/3d/fe/e4d32b089d06f3b5d2f3f1909b1cb450ce2e18ea6e2c1863d2b29ad0090e/types_pyyaml-6.0.12.20261122.tar.gz", hash = "sha256:7fa577c893a1db255cbb02320884ffcb97b7a219fe515bec6c5f15d5d3af41ed", size = 19093, upload-time = "2026-11-22T08:57:28.481Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/4c/71/8dc5553ca25c3a4799ce789f8300d2c3933d427585222c431c77450ed60d/types_pyyaml-6.0.12.20261122-py3-none-any.whl", hash = "sha256:689fbbe883b60471166dede9dba6ac0dbdbcf0ea98062d7ec195430f5bbdb009", size = 21356, upload-time = "2026-11-22T08:57:27.509Z" },
]

[[package]]
name = "typing-extensions"
version = "4.16.0"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/f6/cc/6253133b5bb138fc3306cebfbda2c520f545d36b5be2c7255cc528bb45d6/typing_extensions-4.16.0.tar.gz", hash = "sha256:dc983d19a509c94dba722ee6abd33940f7c05a89e243c47e907eb4db6f1a43e5", size = 113555, upload-time = "2026-07-02T08:40:05.92Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/49/d3/b8441a820a491ddfc024b0b0cf0393375b75ea13866d9c66727e54c2fc80/typing_extensions-4.16.0-py3-none-any.whl", hash = "sha256:481caa481374e813c1b176ada14e97f1f67a4539ce9cfeb3f350d78d6370c2e8", size = 45571, upload-time = "2026-07-02T08:40:04.659Z" },
]

[[package]]
name = "typing-inspection"
version = "0.4.5"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "typing-extensions" },
]
sdist = { url = "https://files.pythonhosted.org/packages/ff/50/0195198eb1d75bab716bb0a813abea4cc394bfa17a92a189f021a34859af/typing_inspection-0.4.5.tar.gz", hash = "sha256:7f16c411e7930dc79596d42ab44672a3fe5f60eb34b781a1647e7872363120c7", size = 81194, upload-time = "2026-11-04T14:13:23.774Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/de/0c/ea2544850a7c135e15033a5c7a8e7211136184b7ae63e2239d557c2b3019/typing_inspection-0.4.5-py3-none-any.whl", hash = "sha256:bc210535442b39e1bf2805e0c7a17dfd6a4ace760c84c7f7d16245d23a6b1c39", size = 14874, upload-time = "2026-11-04T14:13:22.616Z" },
]

[[package]]
name = "tzdata"
version = "2026.6"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/7a/29/6a1391d31cd00ff9e927215a224a880e1e84e826b64ba80a499e51c074d8/tzdata-2026.6.tar.gz", hash = "sha256:85d2cd9c09f81f0bb29db27759fc83af4f1e620efb814f8c5bf8b4cc4feece6d", size = 201017, upload-time = "2026-10-28T09:57:09.137Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/0a/66/9a06c2227fedfd4919f0eaaa8b94377d9730882a7e4f95823c9a331ab5e1/tzdata-2026.6-py2.py3-none-any.whl", hash = "sha256:0a10eec6e13ef16b627fabed9a5f2ba61a62b1c67f327305f4e7e412a70b4aec", size = 348210, upload-time = "2026-10-28T09:57:07.276Z" },
]

[[package]]
name = "uri-template"
version = "1.3.0"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/31/c7/0336f2bd0bcbada6ccef7aaa25e443c118a704f828a0620c6fa0207c1b64/uri-template-1.3.0.tar.gz", hash = "sha256:0e00f8eb65e18c7de20d595a14336e9f337ead580c70934141624b6d1ffdacc7", size = 21678, upload-time = "2023-06-21T01:49:05.374Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/e7/00/3fca040d7cf8a32776d3d81a00c8ee7457e00f80c649f1e4a863c8321ae9/uri_template-1.3.0-py3-none-any.whl", hash = "sha256:a44a133ea12d44a0c0f06d7d42a52d71282e77e2f937d8abd5655b8d56fc1363", size = 11140, upload-time = "2023-06-21T01:49:03.467Z" },
]

[[package]]
name = "uvicorn"
version = "0.55.0"
source = { registry = "https://pypi.org/simple" }
dependencies = [
    { name = "click" },
    { name = "h11" },
]
sdist = { url = "https://files.pythonhosted.org/packages/60/32/ed1b49f4eca183639f1048bc48494c8e24386c865dce1357cd108d5871ea/uvicorn-0.55.0.tar.gz", hash = "sha256:b65ae5f0f30cdcbc26a104b93d7d19723aa5f46fec3915a6c247d5795449331c", size = 114540, upload-time = "2026-11-28T13:03:51.048Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/d2/05/3f8e143f2180eb21ed5e28b3c319143960c797c68852744c4d9116480928/uvicorn-0.55.0-py3-none-any.whl", hash = "sha256:bee604c5af6e15fb0584913c632b222c09db1048c26fc05053203207c4b9e37d", size = 87457, upload-time = "2026-11-28T13:03:49.635Z" },
]

[[package]]
name = "webcolors"
version = "25.10.0"
source = { registry = "https://pypi.org/simple" }
sdist = { url = "https://files.pythonhosted.org/packages/1d/7a/eb316761ec35664ea5174709a68bbd3389de60d4a1ebab8808bfc264ed67/webcolors-25.10.0.tar.gz", hash = "sha256:62abae86504f66d0f6364c2a8520de4a0c47b80c03fc3a5f1815fedbef7c19bf", size = 53491, upload-time = "2025-10-31T07:51:03.977Z" }
wheels = [
    { url = "https://files.pythonhosted.org/packages/e2/cc/e097523dd85c9cf5d354f78310927f1656c422bd7b2613b2db3e3f9a0f2c/webcolors-25.10.0-py3-none-any.whl", hash = "sha256:032c727334856fc0b968f63daa252a1ac93d33db2f5267756623c210e57a4f1d", size = 14905, upload-time = "2025-10-31T07:51:01.778Z" },
]
````

### `validators/__init__.py`

````python
"""validators."""
````

### `validators/custom.py`

````python
from collections.abc import Callable, Mapping

from core.data import Document


def evaluate(
    criteria: Mapping[str, Callable[[Document], bool]], evidence: Document
) -> dict[str, bool]:
    return {name: test(evidence) is True for name, test in criteria.items()}
````

### `validators/diff.py`

````python
from difflib import unified_diff


def diff(before: str, after: str) -> str:
    return "".join(
        unified_diff(
            before.splitlines(keepends=True),
            after.splitlines(keepends=True),
            fromfile="antes",
            tofile="después",
        )
    )
````

### `validators/lint.py`

````python
from pathlib import Path
from subprocess import CompletedProcess

from validators.tests_runner import run_command


def lint(root: Path, timeout: float = 60) -> CompletedProcess[str]:
    return run_command(root, ("uv", "run", "--locked", "ruff", "check", "."), timeout)
````

### `validators/schema.py`

````python
import json
from pathlib import Path

from jsonschema import Draft202012Validator, FormatChecker

from core.data import Document


class Schema202012:
    def __init__(self, path: Path) -> None:
        schema = json.loads(path.read_text(encoding="utf-8"))
        if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
            raise ValueError(f"Se requiere JSON Schema Draft 2020-12: {path}")
        Draft202012Validator.check_schema(schema)
        self.validator = Draft202012Validator(schema, format_checker=FormatChecker())

    def validate(self, document: Document) -> None:
        self.validator.validate(document)
````

### `validators/tests_runner.py`

````python
from collections.abc import Sequence
from pathlib import Path
from subprocess import CompletedProcess, run


def run_command(root: Path, arguments: Sequence[str], timeout: float) -> CompletedProcess[str]:
    return run(arguments, cwd=root, timeout=timeout, text=True, capture_output=True, check=False)


def run_tests(root: Path, timeout: float = 120) -> CompletedProcess[str]:
    return run_command(root, ("uv", "run", "--locked", "pytest", "tests/unit"), timeout)
````
