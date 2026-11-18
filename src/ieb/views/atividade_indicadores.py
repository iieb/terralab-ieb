"""Hub de processamento de indicadores — re-exports dos submódulos.

Extraído do split de atividade_indicadores.py (D16-PRE).
"""

from .atividade_indicadores_utils import (
    _parse_int, _parse_float, _new_indicadores_maps, _create_m2m_result,
)
from .atividade_indicadores_pessoas import (
    _criar_pessoas, _build_erros_fields_pessoas,
)
from .atividade_indicadores_process import (
    _salvar_indicadores, _processar_indicadores,
)

__all__ = [
    '_salvar_indicadores', '_processar_indicadores',
    '_criar_pessoas', '_build_erros_fields_pessoas',
    '_parse_int', '_parse_float', '_new_indicadores_maps', '_create_m2m_result',
]
