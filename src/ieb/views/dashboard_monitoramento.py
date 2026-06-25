"""Dashboard — Monitoramento (rascunhos, registros, metas).

Extraído do split de dashboard.py (Fase 1, R1).
"""

from django.shortcuts import render
from django.contrib.auth.decorators import login_required
from django.db import models as django_models
from ..models import (
    Projeto, Atividade, AtividadeRegistro,
    Meta, MetaFinanciador, Programa,
)
from ..utils.identidade import get_equipe_usuario


@login_required
def meus_rascunhos_view(request):
    """T6: página dedicada /ieb/meus-rascunhos/.

    Lista todos os rascunhos ativos do usuário logado.
    Admin vê seção extra com rascunhos de outros usuários.

    D2 G1: filtrar por equipe (não apenas por usuario).
    """
    is_admin_user = bool(
        request.user and (request.user.is_staff or request.user.is_superuser)
    )
    user_equipe = get_equipe_usuario(request.user)

    if user_equipe:
        meus_rascunhos = (
            AtividadeRegistro.objects
            .filter(
                status=AtividadeRegistro.STATUS_RASCUNHO,
            )
            .filter(
                django_models.Q(equipe_projeto__equipe=user_equipe)
                | django_models.Q(equipe_projeto__isnull=True, usuario=request.user)
            )
            .select_related(
                'projeto', 'componente', 'atividade', 'usuario',
                'equipe_projeto__equipe__instituicao',
            )
            .order_by('-id')
        )
    else:
        meus_rascunhos = (
            AtividadeRegistro.objects
            .filter(
                usuario=request.user,
                status=AtividadeRegistro.STATUS_RASCUNHO,
            )
            .select_related('projeto', 'componente', 'atividade', 'usuario')
            .order_by('-id')
        )

    outros_rascunhos = None
    if is_admin_user:
        outros_rascunhos = (
            AtividadeRegistro.objects
            .filter(status=AtividadeRegistro.STATUS_RASCUNHO)
            .exclude(usuario=request.user)
            .select_related('projeto', 'componente', 'atividade', 'usuario')
            .order_by('-id')[:50]
        )
    return render(request, 'meus_rascunhos.html', {
        'meus_rascunhos': meus_rascunhos,
        'outros_rascunhos': outros_rascunhos,
        'is_admin_viewer': is_admin_user,
    })


@login_required
def monitoramento_registros_view(request):
    """Listagem de AtividadeRegistro com filtros.

    D2 G1: rascunhos de outras equipes não aparecem para não-admin.
    """
    is_admin_user = bool(
        request.user and (request.user.is_staff or request.user.is_superuser)
    )

    qs = AtividadeRegistro.objects.select_related(
        'projeto', 'componente', 'atividade', 'subatividade',
        'equipe_projeto__equipe', 'usuario',
    ).order_by('-data_inicio')

    if not is_admin_user:
        user_equipe = get_equipe_usuario(request.user)
        if user_equipe:
            qs = qs.filter(
                django_models.Q(equipe_projeto__equipe=user_equipe)
                | django_models.Q(usuario=request.user)
                | django_models.Q(status=AtividadeRegistro.STATUS_FINALIZADO)
            )
        else:
            qs = qs.filter(
                django_models.Q(status=AtividadeRegistro.STATUS_FINALIZADO)
                | django_models.Q(usuario=request.user)
            )

    programa_id = request.GET.get('programa')
    projeto_id = request.GET.get('projeto')
    atividade_id = request.GET.get('atividade')
    data_inicio = request.GET.get('data_inicio')
    data_fim = request.GET.get('data_fim')
    status = request.GET.get('status', '')

    if programa_id:
        qs = qs.filter(projeto__programas__id=programa_id)
    if projeto_id:
        qs = qs.filter(projeto_id=projeto_id)
    if atividade_id:
        qs = qs.filter(atividade_id=atividade_id)
    if data_inicio:
        qs = qs.filter(data_inicio__gte=data_inicio)
    if data_fim:
        qs = qs.filter(data_inicio__lte=data_fim)
    if status in (AtividadeRegistro.STATUS_RASCUNHO, AtividadeRegistro.STATUS_FINALIZADO):
        qs = qs.filter(status=status)

    registros = qs.distinct()

    context = {
        'registros': registros,
        'total': registros.count(),
        'programas': Programa.objects.filter(ativo=True).order_by('sigla'),
        'projetos': Projeto.objects.filter(projeto_pai__isnull=True).order_by('nome_fant'),
        'atividades': Atividade.objects.select_related('componente__projeto').order_by('codigo') if projeto_id else [],
        'filtros': request.GET,
        'status_choices': AtividadeRegistro.STATUS_CHOICES,
    }
    return render(request, 'monitoramento_registros.html', context)


@login_required
def monitoramento_metas_view(request):
    """Metas por projeto com realizado e percentual de cumprimento."""
    projeto_id = request.GET.get('projeto')

    base_qs = Meta.objects.select_related(
        'atividade__componente__projeto', 'indicador'
    ).order_by(
        'atividade__componente__projeto__nome_fant',
        'atividade__codigo',
        'indicador__nome',
    )
    fin_qs = MetaFinanciador.objects.select_related(
        'atividade__componente__projeto',
        'indicador_financiador__financiador',
    ).order_by(
        'atividade__componente__projeto__nome_fant',
        'atividade__codigo',
        'indicador_financiador__nome',
    )

    if projeto_id:
        base_qs = base_qs.filter(atividade__componente__projeto_id=projeto_id)
        fin_qs = fin_qs.filter(atividade__componente__projeto_id=projeto_id)

    metas = []
    for m in base_qs:
        metas.append({
            'projeto': m.atividade.componente.projeto.nome_fant,
            'atividade': f"{m.atividade.codigo} — {m.atividade.nome}",
            'indicador': m.indicador.nome,
            'tipo': m.indicador.get_tipo_display(),
            'financiador': None,
            'base': m.base,
            'meta': m.meta,
            'realizado': m.realizado,
            'percentual': m.percentual,
            'data': m.data,
        })
    for m in fin_qs:
        metas.append({
            'projeto': m.atividade.componente.projeto.nome_fant,
            'atividade': f"{m.atividade.codigo} — {m.atividade.nome}",
            'indicador': m.indicador_financiador.nome,
            'tipo': m.indicador_financiador.get_tipo_display(),
            'financiador': m.indicador_financiador.financiador.sigla,
            'base': m.base,
            'meta': m.meta,
            'realizado': m.realizado,
            'percentual': m.percentual,
            'data': m.data,
        })
    metas.sort(key=lambda x: (x['projeto'], x['atividade'], x['indicador']))

    context = {
        'metas': metas,
        'projetos': Projeto.objects.filter(projeto_pai__isnull=True).order_by('nome_fant'),
        'projeto_selecionado': projeto_id,
    }
    return render(request, 'monitoramento_metas.html', context)
