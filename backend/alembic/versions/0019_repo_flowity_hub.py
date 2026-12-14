"""artigos vão para o repo renomeado ninaneev/flowity-hub (era ninaneev/flowity-executive-hub)

Revision ID: 3d5b8e1a6c92
Revises: 2c4a9d7e1f80
Create Date: 2026-12-14 12:00:00

Recria claim_next_due_web_post() com o SQL da 0017 trocando só o repo do canal article.
Mesma assinatura, então os grants da 0017 continuam. O downgrade volta o SQL da 0017.
"""
import importlib.util
from pathlib import Path
from typing import Sequence, Union

from alembic import op


revision: str = "3d5b8e1a6c92"
down_revision: Union[str, Sequence[str], None] = "2c4a9d7e1f80"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

REPO_ANTIGO = "'ninaneev/flowity-executive-hub'"
REPO_NOVO = "'ninaneev/flowity-hub'"


def _funcoes_da_0017() -> list[str]:
    """Reaproveita o SQL da 0017, para não ter duas cópias divergentes."""
    caminho = Path(__file__).with_name("0017_publicar_artigos_e_blog.py")
    spec = importlib.util.spec_from_file_location("web_publish_0017", caminho)
    modulo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(modulo)
    assert all(REPO_ANTIGO in sql for sql in modulo.FUNCOES)
    return modulo.FUNCOES


def _is_postgres() -> bool:
    return op.get_bind().dialect.name == "postgresql"


def upgrade() -> None:
    if _is_postgres():
        for sql in _funcoes_da_0017():
            op.execute(sql.replace(REPO_ANTIGO, REPO_NOVO))
        op.execute("notify pgrst, 'reload schema'")


def downgrade() -> None:
    if _is_postgres():
        for sql in _funcoes_da_0017():
            op.execute(sql)
        op.execute("notify pgrst, 'reload schema'")
