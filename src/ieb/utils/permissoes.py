"""Permissões por ação para AtividadeRegistro (A1 — rascunho / editar / descartar).

Helpers separados por ação para evitar a ambiguidade de um único
`pode_editar(registro, user)`. Cada função reflete uma decisão de
produto fechada no plano A1 v2 (2026-06-10):

- Rascunho: o autor ativo OU admin editam.
- Rascunho: o autor ativo OU admin finalizam.
- Rascunho: SÓ o autor ativo descarta. (Admin não descarta por outro.)
- Finalizado: ninguém edita diretamente; autor OU admin podem reabrir.
- Deletado: ninguém interage pela UI comum.
"""


def is_admin(user):
    """True se o user é staff ou superuser do Django."""
    return bool(user and (user.is_staff or user.is_superuser))


def autor_ativo(registro):
    """True se o registro tem autor e esse autor está ativo."""
    autor = getattr(registro, 'usuario', None)
    return autor is not None and autor.is_active


def pode_editar_rascunho(registro, user):
    if not (user and user.is_authenticated):
        return False
    if registro.is_deleted:
        return False
    if not registro.is_rascunho:
        return False
    # A1 v2: admin pode editar rascunho de qualquer usuário
    if is_admin(user):
        return True
    if not autor_ativo(registro):
        return False
    return registro.usuario_id == user.id


def pode_finalizar(registro, user):
    # A1 v2: admin pode finalizar rascunho de qualquer usuário
    return pode_editar_rascunho(registro, user)


def pode_descartar(registro, user):
    # A1 v2 (2026-06-10): descarte permanece SÓ do autor. Admin não
    # descarta por outro usuário (preserva autonomia do autor).
    if not (user and user.is_authenticated):
        return False
    if registro.is_deleted:
        return False
    if not registro.is_rascunho:
        return False
    if not autor_ativo(registro):
        return False
    return registro.usuario_id == user.id


def pode_reabrir(registro, user):
    if not (user and user.is_authenticated):
        return False
    if registro.is_deleted:
        return False
    if registro.status != registro.STATUS_FINALIZADO:
        return False
    if is_admin(user):
        return True
    return registro.usuario_id == user.id and autor_ativo(registro)
