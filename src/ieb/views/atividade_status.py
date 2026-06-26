from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.shortcuts import get_object_or_404, redirect
from django.views.decorators.http import require_POST

from ..models import AtividadeRegistro
from ..utils.permissoes import (
    pode_descartar,
    pode_finalizar,
    pode_reabrir,
    user_pode_acessar_formulario,
)

__all__ = [
    'atividade_registro_finalizar_view',
    'atividade_registro_reabrir_view',
    'atividade_registro_descartar_view',
]

@login_required
@require_POST
def atividade_registro_finalizar_view(request, pk):
    """POST-only: finaliza um rascunho do usuário logado.

    Review PR #8: valida campos obrigatórios antes de finalizar,
    pois rascunhos podem ter campos nullable vazios.
    """
    # D2 G1: bloquear para usuário sem equipe
    if not user_pode_acessar_formulario(request.user):
        return HttpResponseForbidden(
            'Seu usuário ainda não está vinculado a uma equipe/organização.'
        )

    registro = get_object_or_404(AtividadeRegistro, pk=pk)
    if not pode_finalizar(registro, request.user):
        return HttpResponseForbidden('Você não tem permissão para finalizar este registro.')

    # Validar campos obrigatórios antes de finalizar
    missing = []
    required = {
        'componente': 'Componente',
        'atividade': 'Atividade',
        'data_inicio': 'Data de início',
        'data_final': 'Data de encerramento',
        'descricao': 'Descrição',
        'local': 'Local de realização',
        'email_organizacao': 'E-mail para notificação',
    }
    if not registro.projeto:
        missing.append('Projeto')
    for field, label in required.items():
        val = getattr(registro, field, None)
        if not val:
            missing.append(label)
    if missing:
        messages.error(request, f'Não é possível finalizar. Campos obrigatórios pendentes: {", ".join(missing)}')
        return redirect('atividade_registro_detalhe', pk=registro.pk)

    registro.finalizar()
    messages.success(request, 'Registro finalizado.')
    return redirect('atividade_registro_detalhe', pk=registro.pk)


@login_required
@require_POST
def atividade_registro_reabrir_view(request, pk):
    """POST-only: reabre um registro finalizado (autor ou admin)."""
    registro = get_object_or_404(AtividadeRegistro, pk=pk)
    if not pode_reabrir(registro, request.user):
        return HttpResponseForbidden('Você não tem permissão para reabrir este registro.')
    registro.reabrir()
    messages.success(request, 'Registro reaberto como rascunho.')
    return redirect('atividade_registro_detalhe', pk=registro.pk)


@login_required
@require_POST
def atividade_registro_descartar_view(request, pk):
    """POST-only: descarta (soft delete) um rascunho do usuário logado."""
    registro = get_object_or_404(AtividadeRegistro, pk=pk)
    if not pode_descartar(registro, request.user):
        return HttpResponseForbidden('Você não tem permissão para descartar este registro.')
    registro.soft_delete()
    messages.success(request, 'Registro descartado.')
    return redirect('ieb_index')
