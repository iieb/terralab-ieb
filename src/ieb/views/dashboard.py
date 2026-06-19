import logging

logger = logging.getLogger(__name__)

from django.shortcuts import render
from django.db.models import Count, Q
from django.db.models.functions import TruncMonth
from django.contrib.auth.decorators import login_required

from ..models import (
    Projeto, Atividade, AtividadeRegistro,
    Meta, MetaFinanciador, Programa,
    INDICADOR_TIPO_CHOICES,
)
from ..utils.identidade import get_equipe_usuario
from django.db import models as django_models

# ---------------------------------------------------------------------------
# CONSTANTES
# ---------------------------------------------------------------------------

DANIDA_SCOPE_TYPES = ['pessoas', 'organizacoes', 'area', 'fundos', 'planos']
PIE_COLORS = ['#5b8f5f', '#d39c52', '#8b6f47', '#7b8cde', '#c97b84', '#6f9e9a']

# ---------------------------------------------------------------------------
# VIEWS — Apresentação
# ---------------------------------------------------------------------------


def apresentacao_moore(request):
    return render(request, 'apresentacao_moore.html')


# ---------------------------------------------------------------------------
# DASHBOARD DE MONITORAMENTO
# ---------------------------------------------------------------------------


def _danida_projects_queryset():
    return Projeto.objects.filter(
        Q(financiadores__sigla__icontains='danida') |
        Q(financiadores__nome__icontains='danida') |
        Q(nome__icontains='danida') |
        Q(nome_fant__icontains='danida')
    ).distinct()


def _classificar_percentual_meta(percentual):
    if percentual >= 100:
        return 'Atingida'
    if percentual >= 70:
        return 'Em atenção'
    return 'Crítica'


def _prioridade_status_meta(percentual):
    if percentual < 70:
        return 0
    if percentual < 100:
        return 1
    return 2


def _build_pie_chart(items, label_key, value_key):
    total = sum((item.get(value_key) or 0) for item in items)
    if not total:
        return {
            'total': 0,
            'style': 'conic-gradient(#e9e4d4 0 100%)',
            'legend': [],
        }

    current = 0
    segments = []
    legend = []
    for index, item in enumerate(items):
        value = item.get(value_key) or 0
        if value <= 0:
            continue
        percent = round((value / total) * 100, 1)
        color = PIE_COLORS[index % len(PIE_COLORS)]
        start = current
        end = current + percent
        segments.append(f'{color} {start}% {end}%')
        current = end
        legend.append({
            'label': item.get(label_key),
            'value': value,
            'percent': percent,
            'color': color,
        })

    if legend:
        last = legend[-1]
        adjustment = round(100 - sum(entry['percent'] for entry in legend), 1)
        if adjustment:
            last['percent'] = round(last['percent'] + adjustment, 1)
        segments[-1] = f"{last['color']} {100 - last['percent']}% 100%"

    return {
        'total': total,
        'style': f"conic-gradient({', '.join(segments)})",
        'legend': legend,
    }


@login_required
def dash_danida_view(request):
    """Dashboard executivo inicial para acompanhamento do escopo Danida."""
    projeto_id = request.GET.get('projeto')
    tipo_indicador = request.GET.get('tipo')
    atividade_id_str = request.GET.get('atividade')
    data_inicio = request.GET.get('data_inicio')
    data_fim = request.GET.get('data_fim')

    tipo_label_map = dict(INDICADOR_TIPO_CHOICES)
    tipos_disponiveis = [
        {
            'valor': tipo,
            'label': tipo_label_map.get(tipo, tipo.title()),
            'selecionado': tipo == tipo_indicador,
        }
        for tipo in DANIDA_SCOPE_TYPES
    ]
    tipo_indicador_label = (
        tipo_label_map[tipo_indicador] if tipo_indicador in DANIDA_SCOPE_TYPES else None
    )

    projetos_qs = _danida_projects_queryset().order_by('nome_fant')
    projeto_obj = projetos_qs.filter(id=projeto_id).first() if projeto_id else None
    atividades_qs = Atividade.objects.select_related('componente__projeto').filter(
        componente__projeto__in=projetos_qs
    )
    if projeto_id:
        atividades_qs = atividades_qs.filter(componente__projeto_id=projeto_id)
    atividades_qs = atividades_qs.order_by('codigo', 'nome').distinct()
    atividade_obj = atividades_qs.filter(id=atividade_id_str).first() if atividade_id_str else None
    atividade_id_selecionada = str(atividade_obj.id) if atividade_obj else ''

    registros_qs = AtividadeRegistro.objects.select_related(
        'projeto', 'atividade', 'equipe_projeto__equipe'
    ).filter(projeto__in=projetos_qs)
    metas_qs = Meta.objects.select_related(
        'atividade__componente__projeto', 'indicador'
    ).filter(
        atividade__componente__projeto__in=projetos_qs,
        indicador__tipo__in=DANIDA_SCOPE_TYPES,
    )

    if projeto_id:
        registros_qs = registros_qs.filter(projeto_id=projeto_id)
        metas_qs = metas_qs.filter(atividade__componente__projeto_id=projeto_id)
    if atividade_id_selecionada:
        registros_qs = registros_qs.filter(atividade_id=atividade_id_selecionada)
        metas_qs = metas_qs.filter(atividade_id=atividade_id_selecionada)
    if tipo_indicador in DANIDA_SCOPE_TYPES:
        metas_qs = metas_qs.filter(indicador__tipo=tipo_indicador)
    if data_inicio:
        registros_qs = registros_qs.filter(data_inicio__gte=data_inicio)
        metas_qs = metas_qs.filter(data__gte=data_inicio)
    if data_fim:
        registros_qs = registros_qs.filter(data_inicio__lte=data_fim)
        metas_qs = metas_qs.filter(data__lte=data_fim)

    metas_lista = list(metas_qs)

    # Meta.realizado is a costly @property (aggregation queries per instance).
    # Pre-compute once per meta and reuse throughout to avoid N+1 overhead.
    # TODO: Replace with batch annotation on the queryset when graduating
    #       from prototype to production.
    metas_realizado = {}
    for meta in metas_lista:
        metas_realizado[meta.id] = meta.realizado

    metas_por_tipo = []
    detalhe_metas = []
    metas_atingidas = 0

    for tipo in DANIDA_SCOPE_TYPES:
        metas_tipo = [m for m in metas_lista if m.indicador.tipo == tipo]
        if not metas_tipo:
            continue
        meta_total = sum((m.meta or 0) for m in metas_tipo)
        realizado_total = sum(metas_realizado[m.id] for m in metas_tipo)
        percentual = round((realizado_total / meta_total) * 100, 1) if meta_total else 0
        metas_por_tipo.append({
            'tipo': tipo_label_map.get(tipo, tipo.title()),
            'quantidade_metas': len(metas_tipo),
            'meta_total': meta_total,
            'realizado_total': realizado_total,
            'percentual': percentual,
        })

    for meta in sorted(
        metas_lista,
        key=lambda item: (
            _prioridade_status_meta(
                round((metas_realizado[item.id] / item.meta) * 100, 1) if item.meta else 0
            ),
            round((metas_realizado[item.id] / item.meta) * 100, 1) if item.meta else 0,
            item.data,
            item.atividade.componente.projeto.nome_fant,
            item.atividade.codigo,
            item.indicador.nome,
        )
    ):
        realizado = metas_realizado[meta.id]
        percentual = round((realizado / meta.meta) * 100, 1) if meta.meta else 0
        if percentual >= 100:
            metas_atingidas += 1
        detalhe_metas.append({
            'projeto': meta.atividade.componente.projeto.nome_fant,
            'projeto_id': meta.atividade.componente.projeto.id,
            'atividade': f"{meta.atividade.codigo} — {meta.atividade.nome}",
            'indicador': meta.indicador.nome,
            'tipo': meta.indicador.get_tipo_display(),
            'meta': meta.meta,
            'realizado': realizado,
            'percentual': percentual,
            'status': _classificar_percentual_meta(percentual),
            'prazo': meta.data,
        })

    registros_por_projeto = list(
        registros_qs.values('projeto__id', 'projeto__nome_fant')
        .annotate(total=Count('id'))
        .order_by('projeto__nome_fant')
    )
    max_registros_projeto = max((item['total'] for item in registros_por_projeto), default=0)
    grafico_registros_por_projeto = [
        {
            'projeto': item['projeto__nome_fant'],
            'total': item['total'],
            'largura': round((item['total'] / max_registros_projeto) * 100, 1) if max_registros_projeto else 0,
        }
        for item in registros_por_projeto
    ]
    grafico_metas_por_tipo = []
    for item in metas_por_tipo:
        gauge_percentual = min(item['percentual'], 100)
        gauge_rotation = -90 + (gauge_percentual * 1.8)
        grafico_metas_por_tipo.append({
            **item,
            'barra_percentual': gauge_percentual,
            'barra_percentual_css': f'{gauge_percentual:.1f}'.replace(',', '.'),
            'gauge_percentual': gauge_percentual,
            'gauge_rotation_css': f'{gauge_rotation:.1f}deg'.replace(',', '.'),
        })
    registros_por_mes_qs = list(
        registros_qs.annotate(mes=TruncMonth('data_inicio'))
        .values('mes')
        .annotate(total=Count('id'))
        .order_by('mes')
    )
    max_registros_mes = max((item['total'] for item in registros_por_mes_qs), default=0)
    grafico_registros_periodo = [
        {
            'label': item['mes'].strftime('%m/%Y') if item['mes'] else 'Sem data',
            'total': item['total'],
            'altura': round((item['total'] / max_registros_mes) * 100, 1) if max_registros_mes else 0,
        }
        for item in registros_por_mes_qs
    ]
    pizza_metas_por_tipo = _build_pie_chart(grafico_metas_por_tipo, 'tipo', 'quantidade_metas')
    pizza_registros_por_projeto = _build_pie_chart(grafico_registros_por_projeto, 'projeto', 'total')

    total_metas = len(metas_lista)
    percentual_metas_atingidas = round((metas_atingidas / total_metas) * 100, 1) if total_metas else 0
    metas_criticas = [item for item in detalhe_metas if item['status'] == 'Crítica'][:5]
    metas_em_atencao = [item for item in detalhe_metas if item['status'] == 'Em atenção'][:5]

    context = {
        'projetos': [
            {
                'id': projeto.id,
                'nome_fant': projeto.nome_fant,
                'selecionado': bool(projeto_obj and projeto_obj.id == projeto.id),
            }
            for projeto in projetos_qs
        ],
        'atividades_disponiveis': [
            {
                'id': atividade.id,
                'nome': f"{atividade.codigo} — {atividade.nome}",
                'selecionada': bool(atividade_obj and atividade_obj.id == atividade.id),
            }
            for atividade in atividades_qs
        ],
        'projeto_obj': projeto_obj,
        'projeto_selecionado': projeto_id,
        'atividade_obj': atividade_obj,
        'atividade_selecionada': atividade_id_selecionada,
        'tipo_indicador': tipo_indicador,
        'tipo_indicador_label': tipo_indicador_label,
        'tipos_disponiveis': tipos_disponiveis,
        'data_inicio': data_inicio,
        'data_fim': data_fim,
        'scope_types': [tipo_label_map.get(tipo, tipo.title()) for tipo in DANIDA_SCOPE_TYPES],
        'resumo': {
            'total_projetos': projetos_qs.count() if not projeto_id else projetos_qs.filter(id=projeto_id).count(),
            'total_registros': registros_qs.count(),
            'total_metas': total_metas,
            'indicadores_ativos': len({m.indicador_id for m in metas_lista}),
            'metas_atingidas': metas_atingidas,
            'percentual_metas_atingidas': percentual_metas_atingidas,
        },
        'metas_por_tipo': metas_por_tipo,
        'detalhe_metas': detalhe_metas,
        'metas_criticas': metas_criticas,
        'metas_em_atencao': metas_em_atencao,
        'registros_por_projeto': registros_por_projeto,
        'grafico_metas_por_tipo': grafico_metas_por_tipo,
        'grafico_registros_por_projeto': grafico_registros_por_projeto,
        'grafico_registros_periodo': grafico_registros_periodo,
        'pizza_metas_por_tipo': pizza_metas_por_tipo,
        'pizza_registros_por_projeto': pizza_registros_por_projeto,
        'ultimos_registros': registros_qs.order_by('-data_inicio', '-id')[:10],
    }
    return render(request, 'dash_danida.html', context)


@login_required
def ieb_index_view(request):
    """Portal inicial do IEB — ponto de entrada autenticado em /ieb/."""
    total_registros = AtividadeRegistro.objects.count()
    total_metas = Meta.objects.count()
    total_metas_financiador = MetaFinanciador.objects.count()
    # A1: meus rascunhos ativos (do usuário logado)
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


# ─────────────────────────────────────────────────────────────────────────────
# A1 v2 (2026-06-10) — Página "Meus Rascunhos" dedicada
# ─────────────────────────────────────────────────────────────────────────────


@login_required
def meus_rascunhos_view(request):
    """T6: página dedicada /ieb/meus-rascunhos/.

    Lista todos os rascunhos ativos do usuário logado (não 5, como era na seção
    do portal). Admin vê seção extra com rascunhos de outros usuários.

    D2 G1: filtrar por equipe (não apenas por usuario).
    """
    is_admin_user = bool(
        request.user and (request.user.is_staff or request.user.is_superuser)
    )
    user_equipe = get_equipe_usuario(request.user)

    # D2 G1: se user tem equipe, filtrar rascunhos por equipe_projeto.equipe;
    # fallback legado para rascunhos sem equipe_projeto onde usuario=request.user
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
        # User sem equipe: mostrar apenas rascunhos próprios (legado)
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
            .order_by('-id')[:50]  # limite sensato
        )
    return render(request, 'meus_rascunhos.html', {
        'meus_rascunhos': meus_rascunhos,
        'outros_rascunhos': outros_rascunhos,
        'is_admin_viewer': is_admin_user,
    })


# ─────────────────────────────────────────────────────────────────────────────
# Monitoramento — Registros
# ─────────────────────────────────────────────────────────────────────────────


@login_required
def monitoramento_registros_view(request):
    """Listagem de AtividadeRegistro com filtros por programa, projeto, atividade e data.

    D2 G1: rascunhos de outras equipes não aparecem para não-admin.
    Finalizados visíveis para todos. Admin vê tudo.
    """
    is_admin_user = bool(
        request.user and (request.user.is_staff or request.user.is_superuser)
    )

    qs = AtividadeRegistro.objects.select_related(
        'projeto', 'componente', 'atividade', 'subatividade',
        'equipe_projeto__equipe', 'usuario',
    ).order_by('-data_inicio')

    # D2 G1: filtrar rascunhos por equipe para não-admin
    if not is_admin_user:
        user_equipe = get_equipe_usuario(request.user)
        if user_equipe:
            qs = qs.filter(
                django_models.Q(equipe_projeto__equipe=user_equipe)
                | django_models.Q(usuario=request.user)
                | django_models.Q(status=AtividadeRegistro.STATUS_FINALIZADO)
            )
        else:
            # User sem equipe: só vê finalizados + próprios rascunhos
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
    # A1: filtro opcional por status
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


# ─────────────────────────────────────────────────────────────────────────────
# Monitoramento — Metas
# ─────────────────────────────────────────────────────────────────────────────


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
