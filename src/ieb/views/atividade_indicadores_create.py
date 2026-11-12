"""Fase B: criação de objetos de indicadores a partir dos maps.

Extraído do split de atividade_indicadores_process.py (Fase 1, R2).
Resolve foco_default e materializa os 14 tipos (IEB + Financiador).
"""

from ..models import (
    FocoAtividadeConfig,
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
    Plano,
)
from .atividade_indicadores_utils import _create_m2m_result
from .atividade_indicadores_pessoas import _criar_pessoas


def _criar_objetos_indicadores(atividade_registro, maps):
    """Fase B: resolve foco_default e cria objetos no BD.

    Retorna lista de erros de Pessoas (dicts com 'tipo', 'id', 'erro').
    """
    erros_pessoas = []

    pessoas_map = maps['pessoas_map']
    organizacoes_map = maps['organizacoes_map']
    area_map = maps['area_map']
    areas_protegidas_map = maps['areas_protegidas_map']
    eventos_map = maps['eventos_map']
    redes_map = maps['redes_map']
    pequenos_projetos_map = maps['pequenos_projetos_map']
    fundos_map = maps['fundos_map']
    planos_map = maps['planos_map']
    parcerias_map = maps['parcerias_map']
    produtos_map = maps['produtos_map']
    contratos_map = maps['contratos_map']
    leis_map = maps['leis_map']
    mobilizados_map = maps['mobilizados_map']
    indicadores_por_id = maps['indicadores_por_id']
    fin_pessoas_map = maps['fin_pessoas_map']
    fin_organizacoes_map = maps['fin_organizacoes_map']
    fin_area_map = maps['fin_area_map']
    fin_areas_protegidas_map = maps['fin_areas_protegidas_map']
    fin_eventos_map = maps['fin_eventos_map']
    fin_redes_map = maps['fin_redes_map']
    fin_pequenos_projetos_map = maps['fin_pequenos_projetos_map']
    fin_fundos_map = maps['fin_fundos_map']
    fin_parcerias_map = maps['fin_parcerias_map']
    fin_produtos_map = maps['fin_produtos_map']
    fin_contratos_map = maps['fin_contratos_map']
    fin_leis_map = maps['fin_leis_map']
    fin_mobilizados_map = maps['fin_mobilizados_map']
    indicadores_fin_por_id = maps['indicadores_fin_por_id']

    # D09b: lookup do FocoAtividadeConfig (fallback 'soc_civil')
    foco_default = 'soc_civil'
    atv = atividade_registro.atividade
    if atv:
        config = FocoAtividadeConfig.objects.filter(atividade=atv).first()
        if config:
            foco_default = config.foco

    for data in pessoas_map.values():
        data.setdefault('foco', foco_default)
    for data in organizacoes_map.values():
        data.setdefault('foco', foco_default)
    for data in fin_pessoas_map.values():
        data.setdefault('foco', foco_default)
    for data in fin_organizacoes_map.values():
        data.setdefault('foco', foco_default)

    # ── Indicador base — criação dos objetos ────────────────────────
    for ind_id, data in pessoas_map.items():
        ind = indicadores_por_id.get(ind_id)
        _, err = _criar_pessoas(atividade_registro, indicador=ind, **data)
        if err:
            erros_pessoas.append({'tipo': 'pessoas', 'id': ind_id, 'erro': err})

    for ind_id, data in organizacoes_map.items():
        ind = indicadores_por_id.get(ind_id)
        Organizacoes.objects.create(atividade_registro=atividade_registro, indicador=ind, **data)

    for ind_id, data in area_map.items():
        ind = indicadores_por_id.get(ind_id)
        _create_m2m_result(Area, atividade_registro, ind, data, False)

    for ind_id, data in areas_protegidas_map.items():
        ind = indicadores_por_id.get(ind_id)
        _create_m2m_result(AreasProtegidas, atividade_registro, ind, data, False)

    for ind_id, data in eventos_map.items():
        ind = indicadores_por_id.get(ind_id)
        if any(v for v in data.values()):
            Evento.objects.create(atividade_registro=atividade_registro, indicador=ind, **data)

    for ind_id, data in redes_map.items():
        ind = indicadores_por_id.get(ind_id)
        if data.get('quantidade'):
            Rede.objects.create(atividade_registro=atividade_registro, indicador=ind, **data)

    for ind_id, data in pequenos_projetos_map.items():
        ind = indicadores_por_id.get(ind_id)
        if data.get('quantidade'):
            PequenoProjeto.objects.create(atividade_registro=atividade_registro, indicador=ind, **data)

    for ind_id, data in fundos_map.items():
        ind = indicadores_por_id.get(ind_id)
        if data.get('quantidade'):
            Fundo.objects.create(atividade_registro=atividade_registro, indicador=ind, **data)

    for ind_id, data in planos_map.items():
        ind = indicadores_por_id.get(ind_id)
        plano_id = data.get('plano_id')
        plano = Plano.objects.filter(pk=plano_id).first() if plano_id else None
        if data.get('situacao_nova') and plano:
            plano_registro = Planos(
                atividade_registro=atividade_registro,
                indicador=ind,
                plano=plano,
                situacao_nova=data['situacao_nova']
            )
            plano_registro.save()

    for ind_id, data in parcerias_map.items():
        ind = indicadores_por_id.get(ind_id)
        if data['parcerias']:
            inst = Parcerias(atividade_registro=atividade_registro, indicador=ind)
            inst.save()
            inst.parcerias.set(data['parcerias'])
            inst.total_parcerias = len(data['parcerias'])
            inst.save()

    for ind_id, data in produtos_map.items():
        ind = indicadores_por_id.get(ind_id)
        if data['produtos']:
            inst = Produtos(atividade_registro=atividade_registro, indicador=ind)
            inst.save()
            inst.produtos.set(data['produtos'])
            inst.total_produtos = inst.produtos.count()
            inst.save()

    for ind_id, data in contratos_map.items():
        ind = indicadores_por_id.get(ind_id)
        if data['contratos']:
            inst = Contratos(atividade_registro=atividade_registro, indicador=ind)
            inst.save()
            inst.contratos.set(data['contratos'])
            inst.save()

    for ind_id, data in leis_map.items():
        ind = indicadores_por_id.get(ind_id)
        if data['leis']:
            inst = Leis(atividade_registro=atividade_registro, indicador=ind)
            inst.save()
            inst.leis.set(data['leis'])
            inst.save()

    for ind_id, data in mobilizados_map.items():
        ind = indicadores_por_id.get(ind_id)
        if data['valor_mobilizado'] and data['tipo_apoio'] and data['fonte_apoio']:
            Mobilizados.objects.create(atividade_registro=atividade_registro, indicador=ind, **data)

    # ── IndicadorFinanciador — criação paralela ─────────────────────
    for fin_id, data in fin_pessoas_map.items():
        ind_fin = indicadores_fin_por_id.get(fin_id)
        _, err = _criar_pessoas(atividade_registro, indicador_financiador=ind_fin, **data)
        if err:
            erros_pessoas.append({'tipo': 'pessoas', 'id': fin_id, 'erro': err, 'is_fin': True})

    for fin_id, data in fin_organizacoes_map.items():
        ind_fin = indicadores_fin_por_id.get(fin_id)
        Organizacoes.objects.create(atividade_registro=atividade_registro, indicador_financiador=ind_fin, **data)

    for fin_id, data in fin_area_map.items():
        ind_fin = indicadores_fin_por_id.get(fin_id)
        _create_m2m_result(Area, atividade_registro, ind_fin, data, True)

    for fin_id, data in fin_areas_protegidas_map.items():
        ind_fin = indicadores_fin_por_id.get(fin_id)
        _create_m2m_result(AreasProtegidas, atividade_registro, ind_fin, data, True)

    for fin_id, data in fin_eventos_map.items():
        ind_fin = indicadores_fin_por_id.get(fin_id)
        if any(v for v in data.values()):
            Evento.objects.create(atividade_registro=atividade_registro, indicador_financiador=ind_fin, **data)

    for fin_id, data in fin_redes_map.items():
        ind_fin = indicadores_fin_por_id.get(fin_id)
        if data.get('quantidade'):
            Rede.objects.create(atividade_registro=atividade_registro, indicador_financiador=ind_fin, **data)

    for fin_id, data in fin_pequenos_projetos_map.items():
        ind_fin = indicadores_fin_por_id.get(fin_id)
        if data.get('quantidade'):
            PequenoProjeto.objects.create(atividade_registro=atividade_registro, indicador_financiador=ind_fin, **data)

    for fin_id, data in fin_fundos_map.items():
        ind_fin = indicadores_fin_por_id.get(fin_id)
        if data.get('quantidade'):
            Fundo.objects.create(atividade_registro=atividade_registro, indicador_financiador=ind_fin, **data)

    for fin_id, data in fin_parcerias_map.items():
        ind_fin = indicadores_fin_por_id.get(fin_id)
        if data['parcerias']:
            inst = Parcerias(atividade_registro=atividade_registro, indicador_financiador=ind_fin)
            inst.save()
            inst.parcerias.set(data['parcerias'])
            inst.total_parcerias = len(data['parcerias'])
            inst.save()

    for fin_id, data in fin_produtos_map.items():
        ind_fin = indicadores_fin_por_id.get(fin_id)
        if data['produtos']:
            inst = Produtos(atividade_registro=atividade_registro, indicador_financiador=ind_fin)
            inst.save()
            inst.produtos.set(data['produtos'])
            inst.total_produtos = inst.produtos.count()
            inst.save()

    for fin_id, data in fin_contratos_map.items():
        ind_fin = indicadores_fin_por_id.get(fin_id)
        if data['contratos']:
            inst = Contratos(atividade_registro=atividade_registro, indicador_financiador=ind_fin)
            inst.save()
            inst.contratos.set(data['contratos'])
            inst.save()

    for fin_id, data in fin_leis_map.items():
        ind_fin = indicadores_fin_por_id.get(fin_id)
        if data['leis']:
            inst = Leis(atividade_registro=atividade_registro, indicador_financiador=ind_fin)
            inst.save()
            inst.leis.set(data['leis'])
            inst.save()

    for fin_id, data in fin_mobilizados_map.items():
        ind_fin = indicadores_fin_por_id.get(fin_id)
        if data['valor_mobilizado'] and data['tipo_apoio'] and data['fonte_apoio']:
            Mobilizados.objects.create(atividade_registro=atividade_registro, indicador_financiador=ind_fin, **data)

    return erros_pessoas
