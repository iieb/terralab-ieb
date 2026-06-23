import logging

from django.core.exceptions import ValidationError
from django.db import transaction

from ..models import (
    Indicador,
    IndicadorFinanciador,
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
    Contrato,
    Lei,
    TIs,
    UC,
    PA,
    TUC,
    FOCO_CHOICES,
    REDE_TIPO_CHOICES,
    Plano,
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

    Deleta indicadores antigos do registro e recria a partir dos dados POST.
    Suporta os tipos: pessoas, organizacoes, area, fundos, planos.
    Chamado por _salvar_rascunho, _atividade_registro_process (finalizar) e
    atividade_registro_editar_view (editar + finalizar).
    """
    from django.db import transaction as _tx

    # ── Helpers de parsing ──────────────────────────────────────────────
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

    # ── M2M helper (Area com tis/ucs/pas/tucs) ─────────────────────────
    def _create_m2m_area(ar, ind_or_fin, data, is_fin=False):
        has_restrito = data.get('ha_restrito') is not None
        has_m2m = any(data.get(f) for f in ('tis', 'ucs', 'pas', 'tucs'))
        if not (has_restrito or has_m2m):
            return
        kw = {'atividade_registro': ar}
        if is_fin:
            kw['indicador_financiador'] = ind_or_fin
        else:
            kw['indicador'] = ind_or_fin
        if 'ha_restrito' in data:
            kw['ha_restrito'] = data['ha_restrito']
        inst = Area(**kw)
        inst.save()
        for field in ('tis', 'ucs', 'pas', 'tucs'):
            if data.get(field):
                getattr(inst, field).set(data[field])

        total_ha = float(inst.ha_restrito or 0)
        total_ha += sum(float(x or 0) for x in inst.tis.values_list('area', flat=True))
        total_ha += sum(float(x or 0) for x in inst.ucs.values_list('area', flat=True))
        total_ha += sum(float(x or 0) for x in inst.pas.values_list('area', flat=True))
        total_ha += sum(float(x or 0) for x in inst.tucs.values_list('area', flat=True))
        # Area.save() legado não recalcula total_ha depois do M2M; update evita depender dele.
        Area.objects.filter(pk=inst.pk).update(total_ha=total_ha)

    # ── Deletar indicadores antigos ─────────────────────────────────────
    ar = atividade_registro
    Pessoas.objects.filter(atividade_registro=ar).delete()
    Organizacoes.objects.filter(atividade_registro=ar).delete()
    Area.objects.filter(atividade_registro=ar).delete()
    Fundo.objects.filter(atividade_registro=ar).delete()
    Planos.objects.filter(atividade_registro=ar).delete()

    # ── Parsing do POST ─────────────────────────────────────────────────
    # Maps: {indicador_id: {field: value}}
    pessoas_map = {}
    organizacoes_map = {}
    area_map = {}
    fundos_map = {}
    planos_map = {}
    # Maps para IndicadorFinanciador: {fin_id: {field: value}}
    fin_pessoas_map = {}
    fin_organizacoes_map = {}
    fin_area_map = {}
    fin_fundos_map = {}

    indicadores_por_id = {}
    indicadores_fin_por_id = {}

    for key in post_data:
        if not key.startswith('indicadores_'):
            continue

        is_fin = key.startswith('indicadores_fin_')
        ind_id = None
        fin_id = None
        try:
            if is_fin:
                parts = key.split('_', 3)  # ['indicadores', 'fin', '{id}', '{field}']
                fin_id = int(parts[2])
                field_name = parts[3]
                if fin_id not in indicadores_fin_por_id:
                    indicadores_fin_por_id[fin_id] = IndicadorFinanciador.objects.get(id=fin_id)
                tipo = indicadores_fin_por_id[fin_id].tipo
            else:
                parts = key.split('_', 2)  # ['indicadores', '{id}', '{field}']
                ind_id = int(parts[1])
                field_name = parts[2]
                if ind_id not in indicadores_por_id:
                    indicadores_por_id[ind_id] = Indicador.objects.get(id=ind_id)
                tipo = indicadores_por_id[ind_id].tipo
        except (ValueError, IndexError, Indicador.DoesNotExist, IndicadorFinanciador.DoesNotExist) as e:
            logger.warning("Indicador inválido no POST — chave=%s erro=%s", key, e)
            continue

        value = post_data[key]

        if tipo == 'pessoas':
            _m = fin_pessoas_map if is_fin else pessoas_map
            d = _m.setdefault(fin_id if is_fin else ind_id, {})
            if field_name == 'total_pessoas':
                d['total_pessoas'] = _parse_int(value) or 0
            elif field_name == 'homens':
                d['homens'] = _parse_int(value)
            elif field_name == 'mulheres':
                d['mulheres'] = _parse_int(value)
            elif field_name == 'jovens':
                d['jovens'] = _parse_int(value)
            elif field_name == 'pct_indigenas':
                d['pct_indigenas'] = _parse_int(value)
            elif field_name == 'pct_extrativistas':
                d['pct_extrativistas'] = _parse_int(value)
            elif field_name == 'pct_quilombolas':
                d['pct_quilombolas'] = _parse_int(value)
            elif field_name == 'servidor_publico':
                d['servidor_publico'] = _parse_int(value)
            elif field_name == 'foco':
                d['foco'] = value

        elif tipo == 'organizacoes':
            _m = fin_organizacoes_map if is_fin else organizacoes_map
            d = _m.setdefault(fin_id if is_fin else ind_id, {})
            if field_name == 'total_organizacoes':
                d['total_organizacoes'] = _parse_int(value) or 0
            elif field_name == 'org_sociedade_civil':
                d['org_sociedade_civil'] = _parse_int(value)
            elif field_name == 'org_indigenas':
                d['org_indigenas'] = _parse_int(value)
            elif field_name == 'org_extrativistas':
                d['org_extrativistas'] = _parse_int(value)
            elif field_name == 'org_governo':
                d['org_governo'] = _parse_int(value)
            elif field_name == 'foco':
                d['foco'] = value

        elif tipo == 'area':
            _m = fin_area_map if is_fin else area_map
            d = _m.setdefault(fin_id if is_fin else ind_id,
                              {'tis': [], 'ucs': [], 'pas': [], 'tucs': []})
            if field_name == 'ha_restrito':
                d['ha_restrito'] = _parse_float(value)
            elif field_name in ('tis', 'ucs', 'pas', 'tucs'):
                d[field_name].extend(post_data.getlist(key))

        elif tipo == 'fundos':
            _m = fin_fundos_map if is_fin else fundos_map
            d = _m.setdefault(fin_id if is_fin else ind_id, {})
            if field_name == 'quantidade':
                d['quantidade'] = _parse_int(value) or 0
            elif field_name == 'valor_total':
                d['valor_total'] = _parse_float(value)
            elif field_name == 'tipo':
                d['tipo'] = value

        elif tipo == 'planos' and not is_fin:
            d = planos_map.setdefault(ind_id, {})
            if field_name == 'situacao_nova':
                d['situacao_nova'] = value
            elif field_name == 'plano_id':
                d['plano_id'] = _parse_int(value)

    # ── Criação dos objetos ─────────────────────────────────────────────
    errors = []
    # Indicadores IEB
    for ind_id, data in pessoas_map.items():
        ind = indicadores_por_id.get(ind_id)
        _, err = _criar_pessoas(ar, indicador=ind, **data)
        if err:
            errors.append({'tipo': 'pessoas', 'id': ind_id, 'erro': err})

    for ind_id, data in organizacoes_map.items():
        ind = indicadores_por_id.get(ind_id)
        Organizacoes.objects.create(atividade_registro=ar, indicador=ind, **data)

    for ind_id, data in area_map.items():
        ind = indicadores_por_id.get(ind_id)
        _create_m2m_area(ar, ind, data, is_fin=False)

    for ind_id, data in fundos_map.items():
        ind = indicadores_por_id.get(ind_id)
        if data.get('quantidade'):
            Fundo.objects.create(atividade_registro=ar, indicador=ind, **data)

    for ind_id, data in planos_map.items():
        ind = indicadores_por_id.get(ind_id)
        plano_id = data.get('plano_id')
        plano = Plano.objects.filter(pk=plano_id).first() if plano_id else None
        if data.get('situacao_nova') and plano:
            Planos.objects.create(
                atividade_registro=ar,
                indicador=ind,
                plano=plano,
                situacao_nova=data['situacao_nova'],
            )

    # IndicadoresFinanciador
    for fin_id, data in fin_pessoas_map.items():
        ind_fin = indicadores_fin_por_id.get(fin_id)
        _, err = _criar_pessoas(ar, indicador_financiador=ind_fin, **data)
        if err:
            errors.append({'tipo': 'pessoas', 'id': fin_id, 'erro': err})

    for fin_id, data in fin_organizacoes_map.items():
        ind_fin = indicadores_fin_por_id.get(fin_id)
        Organizacoes.objects.create(atividade_registro=ar, indicador_financiador=ind_fin, **data)

    for fin_id, data in fin_area_map.items():
        ind_fin = indicadores_fin_por_id.get(fin_id)
        _create_m2m_area(ar, ind_fin, data, is_fin=True)

    for fin_id, data in fin_fundos_map.items():
        ind_fin = indicadores_fin_por_id.get(fin_id)
        if data.get('quantidade'):
            Fundo.objects.create(atividade_registro=ar, indicador_financiador=ind_fin, **data)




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
        'modelos_map': {},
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
            prefix = 'indicadores_fin_' if str(e.get('id', '')).startswith('fin_') else 'indicadores_'
            for field_name in err_msg.message_dict:
                if field_name != '__all__':
                    erros_fields.append(f'{prefix}{e["id"]}_{field_name}')
    return erros_fields

