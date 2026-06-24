import logging

from django.core.exceptions import ValidationError
from django.db import transaction

from ..models import (
    Indicador,
    IndicadorFinanciador,
    FocoAtividadeConfig,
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
    Plano,
    TUC,
    FOCO_CHOICES,
    REDE_TIPO_CHOICES,
)

logger = logging.getLogger(__name__)
def _criar_pessoas(atividade_registro, indicador=None, indicador_financiador=None, **data):
    """Cria Pessoas com validação via full_clean(). Retorna (instance, None) ou (None, str_erro).

    Rascunho: caller ignora o erro (aceita dados parciais/inconsistentes).
    Finalizar: caller bloqueia o save se erro não-None.
    """
    dados = {'atividade_registro': atividade_registro}
    if indicador:
        dados['indicador'] = indicador
    if indicador_financiador:
        dados['indicador_financiador'] = indicador_financiador
    dados.update(data)
    p = Pessoas(**dados)
    try:
        p.full_clean()
    except ValidationError as e:
        return None, e
    p.save()
    return p, None



def _salvar_indicadores(atividade_registro, post_data):
    """Persiste indicadores (IEB + Financiador) a partir do POST.

    Deleta indicadores antigos do registro e delega o parse+criação
    completa (14 tipos) para _processar_indicadores.
    Chamado por _salvar_rascunho e atividade_registro_editar_view.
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




def _parse_int(v):
    try:
        return int(v)
    except (ValueError, TypeError):
        return None



def _parse_float(v):
    try:
        return float(str(v).replace(',', '.'))
    except (ValueError, TypeError):
        return None



def _new_indicadores_maps():
    return {
        'pessoas_map': {},
        'organizacoes_map': {},
        'area_map': {},
        'areas_protegidas_map': {},
        'eventos_map': {},
        'redes_map': {},
        'pequenos_projetos_map': {},
        'fundos_map': {},
        'planos_map': {},
        'parcerias_map': {},
        'produtos_map': {},
        'contratos_map': {},
        'leis_map': {},
        'mobilizados_map': {},
        'indicadores_por_id': {},
        'fin_pessoas_map': {},
        'fin_organizacoes_map': {},
        'fin_area_map': {},
        'fin_areas_protegidas_map': {},
        'fin_eventos_map': {},
        'fin_redes_map': {},
        'fin_pequenos_projetos_map': {},
        'fin_fundos_map': {},
        'fin_parcerias_map': {},
        'fin_produtos_map': {},
        'fin_contratos_map': {},
        'fin_leis_map': {},
        'fin_mobilizados_map': {},
        'indicadores_fin_por_id': {},
    }



def _create_m2m_result(Model, ar, ind_or_fin, data, is_fin_flag):
    has_restrito = data.get('ha_restrito') is not None
    has_m2m = any(data.get(f) for f in ('tis', 'ucs', 'pas', 'tucs'))
    if not (has_restrito or has_m2m):
        return
    kw = {'atividade_registro': ar}
    if is_fin_flag:
        kw['indicador_financiador'] = ind_or_fin
    else:
        kw['indicador'] = ind_or_fin
    if 'ha_restrito' in data and hasattr(Model, 'ha_restrito'):
        kw['ha_restrito'] = data['ha_restrito']
    inst = Model(**kw)
    inst.save()
    for field in ('tis', 'ucs', 'pas', 'tucs'):
        if data.get(field):
            getattr(inst, field).set(data[field])
    if Model is Area:
        total_ha = float(getattr(inst, 'ha_restrito', None) or 0)
        total_ha += sum(float(x or 0) for x in inst.tis.values_list('area', flat=True))
        total_ha += sum(float(x or 0) for x in inst.ucs.values_list('area', flat=True))
        total_ha += sum(float(x or 0) for x in inst.pas.values_list('area', flat=True))
        total_ha += sum(float(x or 0) for x in inst.tucs.values_list('area', flat=True))
        Area.objects.filter(pk=inst.pk).update(total_ha=total_ha)
    else:
        inst.save()



def _build_erros_fields_pessoas(erros_pessoas):
    erros_fields = []
    for e in erros_pessoas:
        err_msg = e['erro']
        if hasattr(err_msg, 'message_dict'):
            prefix = 'indicadores_fin_' if e.get('is_fin', False) else 'indicadores_'
            for field_name in err_msg.message_dict:
                if field_name != '__all__':
                    erros_fields.append(f'{prefix}{e["id"]}_{field_name}')
    return erros_fields

def _processar_indicadores(atividade_registro, post_data):
    """Persiste todos os 14 tipos de indicadores (IEB + Financiador) a partir do POST.

    Substitui o bloco inline que existia em _atividade_registro_process.
    Retorna lista de erros de Pessoas (dicts com 'tipo', 'id', 'erro').
    """
    erros_pessoas = []
    maps = _new_indicadores_maps()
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
                ind_fin = IndicadorFinanciador.objects.get(id=indicador_fin_id)
                indicadores_fin_por_id[indicador_fin_id] = ind_fin
                tipo = ind_fin.tipo
            else:
                parts = key.split('_', 2)
                indicador_id = int(parts[1])
                field_name = parts[2]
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

