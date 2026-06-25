"""Processamento de indicadores — fachada (Fase 1, R2).

_salvar_indicadores e _processar_indicadores continuam exportados daqui.
Split em: atividade_indicadores_parse.py (fase A) + atividade_indicadores_create.py (fase B).
"""

from ..models import (
    Pessoas,
    Organizacoes,
    Area,
    AreasProtegidas,
    Evento,
    Rede,
    PequenoProjeto,
    Fundo,
    Planos,
    Parcerias,
    Produtos,
    Contratos,
    Leis,
    Mobilizados,
)
from .atividade_indicadores_utils import _new_indicadores_maps
from .atividade_indicadores_parse import _parse_post_indicadores
from .atividade_indicadores_create import _criar_objetos_indicadores


def _salvar_indicadores(atividade_registro, post_data):
    """Persiste indicadores (IEB + Financiador) a partir do POST.

    Deleta indicadores antigos do registro e delega o parse+criação
    completa (14 tipos) para _processar_indicadores.
    """

    ar = atividade_registro
    Pessoas.objects.filter(atividade_registro=ar).delete()
    Organizacoes.objects.filter(atividade_registro=ar).delete()
    Area.objects.filter(atividade_registro=ar).delete()
    AreasProtegidas.objects.filter(atividade_registro=ar).delete()
    Evento.objects.filter(atividade_registro=ar).delete()
    Rede.objects.filter(atividade_registro=ar).delete()
    PequenoProjeto.objects.filter(atividade_registro=ar).delete()
    Fundo.objects.filter(atividade_registro=ar).delete()
    Planos.objects.filter(atividade_registro=ar).delete()
    Parcerias.objects.filter(atividade_registro=ar).delete()
    Produtos.objects.filter(atividade_registro=ar).delete()
    Contratos.objects.filter(atividade_registro=ar).delete()
    Leis.objects.filter(atividade_registro=ar).delete()
    Mobilizados.objects.filter(atividade_registro=ar).delete()

    return _processar_indicadores(atividade_registro, post_data)


def _processar_indicadores(atividade_registro, post_data):
    """Orquestra parse (Fase A) + criação (Fase B). Retorna erros_pessoas."""
    maps = _new_indicadores_maps()
    _parse_post_indicadores(post_data, maps)
    return _criar_objetos_indicadores(atividade_registro, maps)
