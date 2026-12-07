"""autopost: claim separado para carrossel (2+ carousel_slide com public_url)

Revision ID: 3d5b8e1f4a92
Revises: 2c4a9d7e1f80
Create Date: 2026-12-07 12:00:00

claim_next_due_post() (0013/0014) só devolve post com 0 assets ou 1 imagem com public_url, então
carrossel nunca é pego. Esta migration NÃO muda esse claim (o cenário atual do Make continua igual,
e nunca vai postar o slide 1 sozinho por engano). Ela só cria claim_next_due_carousel(), que devolve
os slides em ordem em slide_urls. Sem uma rota nova no Make que chame essa função e poste várias
imagens no LinkedIn, nada muda em produção. NÃO aplicada no banco vivo: a Nina decide.
O downgrade apaga a função nova.
"""
from typing import Sequence, Union

from alembic import op


revision: str = "3d5b8e1f4a92"
down_revision: Union[str, Sequence[str], None] = "2c4a9d7e1f80"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

COMMENTARY = (
    "concat_ws(E'\n\n', nullif(btrim(p.hook), ''), nullif(btrim(p.body), ''), nullif(btrim(p.cta), ''))"
)

# Mesmo filtro da 0014 (fim de hoje em São Paulo), trocando só a regra dos assets
FIM_DE_HOJE = (
    "((date_trunc('day', now() at time zone 'America/Sao_Paulo') + interval '1 day')"
    " at time zone 'America/Sao_Paulo')"
)


def _due(a: str) -> str:
    return f"""
      {a}.status = 'scheduled'
  and {a}.channel = 'linkedin'
  and {a}.scheduled_at is not null
  and {a}.scheduled_at < {FIM_DE_HOJE}
  and {a}.published_at is null
  and {a}.linkedin_post_urn is null
  and (select count(*) from public.post_assets pa where pa.post_id = {a}.id) >= 2
  and not exists (
        select 1 from public.post_assets pa
         where pa.post_id = {a}.id
           and (pa.kind <> 'carousel_slide' or pa.public_url is null)
      )
"""


UPGRADE_SQL = [
    f"""
create or replace function public.claim_next_due_carousel()
returns table (id integer, commentary text, scheduled_at timestamp without time zone,
               slide_urls text[])
language sql
security definer
set search_path = public
as $$
  update public.posts p
     set status = 'publishing',
         updated_at = now()
   where p.id = (
           select q.id
             from public.posts q
            where {_due('q')}
            order by q.scheduled_at, q.id
            limit 1
              for update skip locked
         )
  returning p.id::integer, {COMMENTARY}, p.scheduled_at::timestamp,
            array(select pa.public_url::text from public.post_assets pa
                   where pa.post_id = p.id order by pa.position, pa.id);
$$
""",
    "revoke all on function public.claim_next_due_carousel() from public",
    """
do $$
begin
  if exists (select 1 from pg_roles where rolname = 'anon') then
    revoke all on function public.claim_next_due_carousel() from anon;
  end if;
  if exists (select 1 from pg_roles where rolname = 'authenticated') then
    revoke all on function public.claim_next_due_carousel() from authenticated;
  end if;
  if exists (select 1 from pg_roles where rolname = 'service_role') then
    grant execute on function public.claim_next_due_carousel() to service_role;
  end if;
end
$$
""",
    "notify pgrst, 'reload schema'",
]


def _is_postgres() -> bool:
    return op.get_bind().dialect.name == "postgresql"


def upgrade() -> None:
    if _is_postgres():
        for statement in UPGRADE_SQL:
            op.execute(statement)


def downgrade() -> None:
    if _is_postgres():
        op.execute("drop function if exists public.claim_next_due_carousel()")
