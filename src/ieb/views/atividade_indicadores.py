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
    completa (14 tipos) para _processar_indicadores (definida em atividade.py).
    Chamado por _salvar_rascunho e atividade_registro_editar_view.
    """
    from .atividade import _processar_indicadores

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

