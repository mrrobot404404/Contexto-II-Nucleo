from pathlib import Path

from alembic import op

revision = "0003_approval_resume"
down_revision = "0002_approval_queue"
branch_labels = None
depends_on = None


def upgrade() -> None:
    ddl = Path(__file__).with_suffix(".sql").read_text(encoding="utf-8")
    for statement in ddl.split("-- statement\n"):
        if statement.strip():
            op.get_bind().exec_driver_sql(statement)


def downgrade() -> None:
    # A downgrade would discard evidence of consumed approvals and reservations.
    raise RuntimeError("Reversión destructiva no autorizada; usar respaldo y conciliación")
