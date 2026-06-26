"""Fachada do dashboard — split em submódulos (Fase 1, R1).

Símbolos re-exportados para preservar todos os imports existentes
(`from .dashboard import X` em views/__init__.py e urls.py).
"""

from .dashboard_apresentacao import (  # noqa: F401
    apresentacao_moore, ieb_index_view,
)
from .dashboard_danida import (  # noqa: F401
    DANIDA_SCOPE_TYPES, PIE_COLORS,
    _danida_projects_queryset, _classificar_percentual_meta,
    _prioridade_status_meta, _build_pie_chart,
    dash_danida_view,
)
from .dashboard_monitoramento import (  # noqa: F401
    meus_rascunhos_view, monitoramento_registros_view, monitoramento_metas_view,
)

__all__ = [
    'apresentacao_moore', 'ieb_index_view',
    'DANIDA_SCOPE_TYPES', 'PIE_COLORS',
    '_danida_projects_queryset', '_classificar_percentual_meta',
    '_prioridade_status_meta', '_build_pie_chart', 'dash_danida_view',
    'meus_rascunhos_view', 'monitoramento_registros_view', 'monitoramento_metas_view',
]
