from pathlib import Path

from alembic import op

revision = "0005_p1_actor"
down_revision = "0004_gateway_audit"
branch_labels = None
depends_on = None


def upgrade() -> None:
    ddl = Path(__file__).with_suffix(".sql").read_text(encoding="utf-8")
    for statement in ddl.split("-- statement\n"):
        if statement.strip():
            op.get_bind().exec_driver_sql(statement)


def downgrade() -> None:
    raise RuntimeError("Reversión destructiva no autorizada; usar respaldo y conciliación")
