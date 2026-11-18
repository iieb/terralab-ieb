"""Dashboard — Apresentação e Portal.

Extraído do split de dashboard.py (Fase 1, R1).
"""

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from ..models import (
    AtividadeRegistro,
    Meta,
    MetaFinanciador,
)


def apresentacao_moore(request):
    return render(request, 'apresentacao_moore.html')


@login_required
def ieb_index_view(request):
    """Portal inicial do IEB — ponto de entrada autenticado em /ieb/."""
    total_registros = AtividadeRegistro.objects.count()
    total_metas = Meta.objects.count()
    total_metas_financiador = MetaFinanciador.objects.count()
    meus_rascunhos = AtividadeRegistro.objects.filter(
        usuario=request.user,
        status=AtividadeRegistro.STATUS_RASCUNHO,
    ).select_related('projeto', 'componente', 'atividade').order_by('-id')[:5]
    context = {
        'total_registros': total_registros,
        'total_metas': total_metas,
        'total_metas_financiador': total_metas_financiador,
        'meus_rascunhos': meus_rascunhos,
    }
    return render(request, 'ieb_portal.html', context)
