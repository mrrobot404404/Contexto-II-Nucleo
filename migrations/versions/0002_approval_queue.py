from pathlib import Path

from alembic import op

revision = "0002_approval_queue"
down_revision = "0001_nucleo_lab"
branch_labels = None
depends_on = None


def upgrade() -> None:
    ddl = Path(__file__).with_suffix(".sql").read_text(encoding="utf-8")
    for statement in ddl.split("-- statement\n"):
        if statement.strip():
            op.get_bind().exec_driver_sql(statement)


def downgrade() -> None:
    # No borrar evidencia de decisiones durante una reversión.
    op.execute("""
        DO $$ BEGIN
            IF EXISTS (SELECT 1 FROM nucleo_lab.approval_requests WHERE resolved_at IS NOT NULL)
            THEN RAISE EXCEPTION 'Existen decisiones: conservar migración de auditoría'; END IF;
        END $$
    """)
    op.execute("DROP FUNCTION nucleo_lab.resolve_approval(uuid,text,text,text,text)")
    op.execute('GRANT INSERT ON nucleo_lab.approval_decisions TO "policy"')
    op.execute("ALTER TABLE nucleo_lab.approval_requests DROP COLUMN resolved_at")
