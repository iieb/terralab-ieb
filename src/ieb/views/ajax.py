from django.http import JsonResponse
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required

from ..models import (
    Programa, Projeto, Componente, Atividade, EquipeProjeto,
    Indicador, IndicadorFinanciador, Meta, MetaFinanciador,
    AtividadeRegistro, Instituicao,
    TIs, Plano,
)

import logging
logger = logging.getLogger(__name__)

__all__ = [
    'load_componentes', 'load_atividades', 'load_subatividades',
    'load_equipes', 'load_equipes_adicionais',
    'load_projeto_organizacoes', 'load_projeto_usuarios',
    'load_indicadores', 'load_tis',
    'logger',
]

@login_required
def load_componentes(request):
    projeto_id = request.GET.get('projeto')
    if not projeto_id or not str(projeto_id).isdigit():
        return JsonResponse([], safe=False)
    componentes = Componente.objects.filter(projeto_id=projeto_id).all()
    componente_data = [{'id': componente.id, 'nome': str(componente)} for componente in componentes]
    return JsonResponse(componente_data, safe=False)


@login_required
def load_atividades(request):
    componente_id = request.GET.get('componente')
    if not componente_id or not str(componente_id).isdigit():
        return JsonResponse([], safe=False)
    atividades = Atividade.objects.filter(componente_id=componente_id).all()
    atividade_data = [{'id': atividade.id, 'nome': str(atividade)} for atividade in atividades]
    return JsonResponse(atividade_data, safe=False)


@login_required
def load_subatividades(request):
    atividade_id = request.GET.get('atividade')
    if not atividade_id or not str(atividade_id).isdigit():
        return JsonResponse([], safe=False)
    from ..models import Subatividade
    subatividades = Subatividade.objects.filter(atividade_id=atividade_id)
    data = [{'id': s.id, 'nome': str(s)} for s in subatividades]
    # D06: opção "Outros" para texto livre
    data.append({'id': 'outro', 'nome': 'Outros'})
    return JsonResponse(data, safe=False)


@login_required
def load_equipes(request):
    projeto_id = request.GET.get('projeto')
    if not projeto_id or not str(projeto_id).isdigit():
        return JsonResponse([], safe=False)
    equipes = EquipeProjeto.objects.filter(projeto_id=projeto_id).all()
    equipes_data = [{'id': equipe.id, 'nome': str(equipe)} for equipe in equipes]
    return JsonResponse(equipes_data, safe=False)


@login_required
def load_equipes_adicionais(request):
    projeto_id = request.GET.get('projeto')
    if not projeto_id or not str(projeto_id).isdigit():
        return JsonResponse([], safe=False)
    equipes = EquipeProjeto.objects.filter(projeto_id=projeto_id).all()
    return JsonResponse(list(equipes.values('id', 'equipe__nome')), safe=False)


@login_required
def load_projeto_organizacoes(request):
    projeto_id = request.GET.get('projeto')

    # Validate parameter early
    if not projeto_id or not str(projeto_id).isdigit():
        return JsonResponse([], safe=False)

    organizacoes = (
        Instituicao.objects
        .filter(equipe__equipeprojeto__projeto_id=projeto_id)
        .filter(equipe__membroequipe__user__isnull=False)
        .distinct()
        .order_by('sigla', 'nome')
    )
    data = [
        {
            'id': org.id,
            'nome': org.nome,
            'sigla': org.sigla,
            'label': org.sigla or org.nome,
        }
        for org in organizacoes
    ]
    return JsonResponse(data, safe=False)


@login_required
def load_projeto_usuarios(request):
    projeto_id = request.GET.get('projeto')
    instituicao_id = request.GET.get('instituicao')

    # Validate parameters early
    if not projeto_id or not str(projeto_id).isdigit():
        return JsonResponse([], safe=False)
    if not instituicao_id or not str(instituicao_id).isdigit():
        return JsonResponse([], safe=False)

    User = get_user_model()
    usuarios = (
        User.objects
        .select_related('membroequipe__equipe', 'membroequipe__equipe__instituicao')
        .filter(
            membroequipe__equipe__equipeprojeto__projeto_id=projeto_id,
            membroequipe__equipe__instituicao_id=instituicao_id,
        )
        .distinct()
        .order_by('first_name', 'last_name', 'username')
    )
    # Single query: pre-fetch EquipeProjeto IDs to avoid N+1
    ep_map = dict(
        EquipeProjeto.objects
        .filter(projeto_id=projeto_id, equipe__membroequipe__user__in=usuarios)
        .values_list('equipe__membroequipe__user_id', 'id')
    )
    data = []
    for user in usuarios:
        equipe = user.membroequipe.equipe
        ep_id = ep_map.get(user.id)
        if ep_id is None:
            continue  # skip if no EquipeProjeto found (shouldn't happen, but safe)
        nome = user.get_full_name() or user.username
        org_label = equipe.instituicao.sigla or equipe.instituicao.nome
        cargo = equipe.cargo or ''
        label = f'{nome} — {cargo} ({org_label})' if cargo else f'{nome} ({org_label})'
        data.append({
            'user_id': user.id,
            'equipe_projeto_id': ep_id,
            'nome': nome,
            'username': user.username,
            'email': user.email,
            'cargo': cargo,
            'organizacao': org_label,
            'label': label,
        })
    return JsonResponse(data, safe=False)

@login_required
def load_indicadores(request):
    atividade_id = request.GET.get('atividade')
    projeto_id = request.GET.get('projeto')

    # Indicadores base
    base_qs = Indicador.objects.all()
    if projeto_id:
        base_qs = base_qs.filter(projeto_indicadores__projeto_id=projeto_id)
    if atividade_id:
        base_qs = base_qs.filter(meta__atividade_id=atividade_id)

    # Indicadores de financiador
    fin_qs = IndicadorFinanciador.objects.all()
    if projeto_id:
        fin_qs = fin_qs.filter(projeto_indicadores_fin__projeto_id=projeto_id)
    if atividade_id:
        fin_qs = fin_qs.filter(metas__atividade_id=atividade_id)

    planos_qs = Plano.objects.all()
    if projeto_id:
        planos_qs = planos_qs.filter(tis__projetoti__projeto_id=projeto_id).distinct()
    available_plans = list(planos_qs.values('id', 'nome', 'situacao', 'tipo'))

    DESAG_FIELDS = [
        'desag_homens', 'desag_mulheres', 'desag_jovens',
        'desag_pct', 'desag_pct_indigenas', 'desag_pct_extrativistas', 'desag_pct_quilombolas',
        'desag_servidor_publico', 'tem_foco',
        'desag_org_sc', 'desag_org_indigenas', 'desag_org_extrativistas', 'desag_org_governo',
        'desag_restrito', 'desag_direto', 'desag_indireto',
        'desag_ti', 'desag_uc', 'desag_pa', 'desag_tuc',
        'desag_formacoes', 'desag_seminarios', 'desag_encontros', 'desag_reunioes',
        'desag_participantes',
    ]

    data = [
        {
            'id': i.id, 'nome': i.nome, 'tipo': i.tipo,
            'available_plans': available_plans if i.tipo == 'planos' else None,
            'financiador_nome': None, 'is_fin': False,
            'desagregacoes': {f: getattr(i, f) for f in DESAG_FIELDS},
        }
        for i in base_qs.distinct()
    ] + [
        {
            'id': i.id, 'nome': i.nome, 'tipo': i.tipo,
            'available_plans': available_plans if i.tipo == 'planos' else None,
            'financiador_nome': i.financiador.sigla, 'is_fin': True,
            'desagregacoes': {f: getattr(i, f) for f in DESAG_FIELDS},
        }
        for i in fin_qs.select_related('financiador').distinct()
    ]

    # Garantir que toda atividade tenha um indicador do tipo 'pessoas'
    # (ignorar indicadores financiador — o virtual é sempre nível atividade)
    if not any(item['tipo'] == 'pessoas' and not item['is_fin'] for item in data):
        data.append({
            'id': -999, 'nome': 'Pessoas', 'tipo': 'pessoas',
            'available_plans': None, 'financiador_nome': None, 'is_fin': False,
            'desagregacoes': {
                'desag_homens': 1, 'desag_mulheres': 1, 'desag_jovens': 1,
                'desag_pct': 0, 'desag_pct_indigenas': 1, 'desag_pct_extrativistas': 0,
                'desag_pct_quilombolas': 0, 'desag_servidor_publico': 0,
                'tem_foco': 1,
                'desag_org_sc': 0, 'desag_org_indigenas': 0, 'desag_org_extrativistas': 0,
                'desag_org_governo': 0,
                'desag_restrito': 0, 'desag_direto': 0, 'desag_indireto': 0,
                'desag_ti': 0, 'desag_uc': 0, 'desag_pa': 0, 'desag_tuc': 0,
                'desag_formacoes': 0, 'desag_seminarios': 0, 'desag_encontros': 0,
                'desag_reunioes': 0, 'desag_participantes': 0,
            },
        })
    return JsonResponse(data, safe=False)


@login_required
def load_tis(request):
    """D12+D13: Retorna TIs filtradas por região."""
    regiao = request.GET.get('regiao', '')
    tis = TIs.objects.all()
    if regiao:
        tis = tis.filter(regiao=regiao)
    data = list(tis.values('id', 'nome', 'regiao').order_by('nome'))
    return JsonResponse(data, safe=False)
