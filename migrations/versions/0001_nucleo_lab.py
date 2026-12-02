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
