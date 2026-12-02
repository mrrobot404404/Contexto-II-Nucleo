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
