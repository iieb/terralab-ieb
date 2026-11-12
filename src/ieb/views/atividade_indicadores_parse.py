"""Fase A: parse do POST de indicadores em maps.

Extraído do split de atividade_indicadores_process.py (Fase 1, R2).
Percre as chaves 'indicadores_*' do POST e preenche os maps de dados.
"""

import logging

from ..models import (
    Indicador,
    IndicadorFinanciador,
)
from .atividade_indicadores_utils import _parse_int, _parse_float

logger = logging.getLogger(__name__)


def _parse_post_indicadores(post_data, maps):
    """Fase A: percorre chaves 'indicadores_*' do POST e preenche os maps.

    Não toca no banco (exceto lookup Indicador/IndicadorFinanciador por id).
    """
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

    for key in post_data:
        if not key.startswith('indicadores_'):
            continue
        is_fin = key.startswith('indicadores_fin_')
        try:
            if is_fin:
                parts = key.split('_', 3)
                indicador_fin_id = int(parts[2])
                field_name = parts[3]
                if indicador_fin_id == -999:
                    tipo = 'pessoas'
                    indicador = None
                    indicador_fin = None
                else:
                    ind_fin = IndicadorFinanciador.objects.get(id=indicador_fin_id)
                    indicadores_fin_por_id[indicador_fin_id] = ind_fin
                    tipo = ind_fin.tipo
            else:
                parts = key.split('_', 2)
                indicador_id = int(parts[1])
                field_name = parts[2]
                if indicador_id == -999:
                    tipo = 'pessoas'
                    indicador = None
                    indicador_fin = None
                else:
                    indicador = Indicador.objects.get(id=indicador_id)
                    indicadores_por_id[indicador_id] = indicador
                    tipo = indicador.tipo
        except (ValueError, IndexError, Indicador.DoesNotExist, IndicadorFinanciador.DoesNotExist) as e:
            logger.warning("Indicador inválido no POST de AtividadeRegistro — chave=%s erro=%s", key, e)
            continue
        value = post_data[key]
        _id   = indicador_fin_id if is_fin else indicador_id

        if tipo == 'pessoas':
            _m = fin_pessoas_map if is_fin else pessoas_map
            d = _m.setdefault(_id, {})
            if field_name == 'total_pessoas': d['total_pessoas'] = _parse_int(value) or 0
            elif field_name == 'homens': d['homens'] = _parse_int(value)
            elif field_name == 'mulheres': d['mulheres'] = _parse_int(value)
            elif field_name == 'jovens': d['jovens'] = _parse_int(value)
            elif field_name == 'pct_indigenas': d['pct_indigenas'] = _parse_int(value)
            elif field_name == 'pct_extrativistas': d['pct_extrativistas'] = _parse_int(value)
            elif field_name == 'pct_quilombolas': d['pct_quilombolas'] = _parse_int(value)
            elif field_name == 'servidor_publico': d['servidor_publico'] = _parse_int(value)
            elif field_name == 'foco': d['foco'] = value

        elif tipo == 'organizacoes':
            _m = fin_organizacoes_map if is_fin else organizacoes_map
            d = _m.setdefault(_id, {})
            if field_name == 'total_organizacoes': d['total_organizacoes'] = _parse_int(value) or 0
            elif field_name == 'org_sociedade_civil': d['org_sociedade_civil'] = _parse_int(value)
            elif field_name == 'org_indigenas': d['org_indigenas'] = _parse_int(value)
            elif field_name == 'org_extrativistas': d['org_extrativistas'] = _parse_int(value)
            elif field_name == 'org_governo': d['org_governo'] = _parse_int(value)
            elif field_name == 'foco': d['foco'] = value
        elif tipo == 'area':
            _m = fin_area_map if is_fin else area_map
            d = _m.setdefault(_id, {'tis': [], 'ucs': [], 'pas': [], 'tucs': []})
            if field_name == 'ha_restrito': d['ha_restrito'] = _parse_float(value)
            elif field_name == 'tis': d['tis'].extend(post_data.getlist(key))
            elif field_name == 'ucs': d['ucs'].extend(post_data.getlist(key))
            elif field_name == 'pas': d['pas'].extend(post_data.getlist(key))
            elif field_name == 'tucs': d['tucs'].extend(post_data.getlist(key))
        elif tipo == 'areas_protegidas':
            _m = fin_areas_protegidas_map if is_fin else areas_protegidas_map
            d = _m.setdefault(_id, {'tis': [], 'ucs': [], 'pas': [], 'tucs': []})
            if field_name == 'tis': d['tis'].extend(post_data.getlist(key))
            elif field_name == 'ucs': d['ucs'].extend(post_data.getlist(key))
            elif field_name == 'pas': d['pas'].extend(post_data.getlist(key))
            elif field_name == 'tucs': d['tucs'].extend(post_data.getlist(key))
        elif tipo == 'eventos':
            _m = fin_eventos_map if is_fin else eventos_map
            d = _m.setdefault(_id, {})
            if field_name == 'formacoes': d['formacoes'] = _parse_int(value)
            elif field_name == 'seminarios': d['seminarios'] = _parse_int(value)
            elif field_name == 'encontros': d['encontros'] = _parse_int(value)
            elif field_name == 'reunioes': d['reunioes'] = _parse_int(value)
            elif field_name == 'participantes': d['participantes'] = _parse_int(value)
        elif tipo == 'redes':
            _m = fin_redes_map if is_fin else redes_map
            d = _m.setdefault(_id, {})
            if field_name == 'nome': d['nome'] = value
            elif field_name == 'tipo': d['tipo'] = value
            elif field_name == 'quantidade': d['quantidade'] = _parse_int(value) or 0
        elif tipo == 'pequenos_projetos':
            _m = fin_pequenos_projetos_map if is_fin else pequenos_projetos_map
            d = _m.setdefault(_id, {})
            if field_name == 'quantidade': d['quantidade'] = _parse_int(value) or 0
            elif field_name == 'tipo': d['tipo'] = value
            elif field_name == 'tema': d['tema'] = value
            elif field_name == 'valor_total': d['valor_total'] = _parse_float(value)
        elif tipo == 'fundos':
            _m = fin_fundos_map if is_fin else fundos_map
            d = _m.setdefault(_id, {})
            if field_name == 'quantidade': d['quantidade'] = _parse_int(value) or 0
            elif field_name == 'valor_total': d['valor_total'] = _parse_float(value)
            elif field_name == 'tipo': d['tipo'] = value
        elif tipo == 'planos' and not is_fin:
            d = planos_map.setdefault(_id, {})
            if field_name == 'situacao_nova': d['situacao_nova'] = value
            elif field_name == 'plano_id': d['plano_id'] = _parse_int(value)
        elif tipo == 'parcerias':
            _m = fin_parcerias_map if is_fin else parcerias_map
            d = _m.setdefault(_id, {'parcerias': []})
            if field_name == 'parcerias': d['parcerias'].extend(post_data.getlist(key))
        elif tipo == 'produtos':
            _m = fin_produtos_map if is_fin else produtos_map
            d = _m.setdefault(_id, {'produtos': []})
            if field_name == 'produtos': d['produtos'].extend(post_data.getlist(key))
        elif tipo == 'contratos':
            _m = fin_contratos_map if is_fin else contratos_map
            d = _m.setdefault(_id, {'contratos': []})
            if field_name == 'contratos': d['contratos'].extend(post_data.getlist(key))
        elif tipo == 'leis_politicas':
            _m = fin_leis_map if is_fin else leis_map
            d = _m.setdefault(_id, {'leis': []})
            if field_name == 'leis': d['leis'].extend(post_data.getlist(key))
        elif tipo == 'mobilizados':
            _m = fin_mobilizados_map if is_fin else mobilizados_map
            d = _m.setdefault(_id, {'valor_mobilizado': None, 'tipo_apoio': None, 'fonte_apoio': None})
            if field_name == 'valor_mobilizado': d['valor_mobilizado'] = value
            elif field_name == 'tipo_apoio': d['tipo_apoio'] = value
            elif field_name == 'fonte_apoio': d['fonte_apoio'] = value
