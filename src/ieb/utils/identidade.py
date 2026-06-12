"""Helpers de identidade operacional — User ↔ MembroEquipe ↔ Equipe ↔ Instituicao.

Centraliza resolução de equipe/organização do usuário.
Usa o modelo existente MembroEquipe (OneToOneField User → FK Equipe).
"""
from django.core.exceptions import ObjectDoesNotExist


def get_membro_equipe(user):
    """Retorna MembroEquipe do user ou None."""
    if not user or not getattr(user, 'is_authenticated', False):
        return None
    try:
        return user.membroequipe
    except ObjectDoesNotExist:
        return None


def get_equipe_usuario(user):
    """Retorna Equipe do user ou None."""
    membro = get_membro_equipe(user)
    if membro is None:
        return None
    return membro.equipe


def get_instituicao_usuario(user):
    """Retorna Instituicao do user ou None."""
    equipe = get_equipe_usuario(user)
    if equipe is None:
        return None
    return equipe.instituicao


def usuario_tem_equipe(user):
    """True se user autenticado tem MembroEquipe válido."""
    return get_membro_equipe(user) is not None


def display_usuario_com_organizacao(user):
    """Retorna string 'Nome (Organização)' para exibição em templates.

    Regras:
    - Nome: get_full_name() se existir e não vazio, senão username.
    - Organização: instituicao.sigla se existir, senão instituicao.nome.
    - Sem organização: 'Nome (sem organização)'.
    - user None ou não autenticado: 'Usuário não informado'.
    """
    if not user or not getattr(user, 'is_authenticated', False):
        return 'Usuário não informado'

    nome = user.get_full_name() or user.username

    instituicao = get_instituicao_usuario(user)
    if instituicao is None:
        return f'{nome} (sem organização)'

    org = instituicao.sigla or instituicao.nome
    return f'{nome} ({org})'
