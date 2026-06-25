"""Funções de criação e validação de Pessoas para processamento de indicadores.

Extraído do split de atividade_indicadores.py (D16-PRE).

D16: PESSOAS_CONFIG é mergeado em todos os tipos de indicadores
para que campos de pessoas sejam obrigatórios em todas atividades.
"""

from django.core.exceptions import ValidationError

from ..models import Pessoas


# D16: Config compartilhada de campos de pessoas
PESSOAS_CONFIG = [
    {"name": "total_pessoas", "type": "number", "label": "Total de Pessoas"},
    {"name": "homens", "type": "number", "label": "Homens", "desag_key": "desag_homens"},
    {"name": "mulheres", "type": "number", "label": "Mulheres", "desag_key": "desag_mulheres"},
    {"name": "jovens", "type": "number", "label": "Jovens", "desag_key": "desag_jovens"},
    {"name": "pct_indigenas", "type": "number", "label": "Indígenas", "placeholder": "Nº efetivo de indígenas", "desag_key": "desag_pct_indigenas"},
    {"name": "pct_extrativistas", "type": "number", "label": "Extrativistas", "placeholder": "Nº efetivo de extrativistas", "desag_key": "desag_pct_extrativistas"},
    {"name": "pct_quilombolas", "type": "number", "label": "Quilombolas", "placeholder": "Nº efetivo de quilombolas", "desag_key": "desag_pct_quilombolas"},
    {"name": "servidor_publico", "type": "number", "label": "Servidor Público", "desag_key": "desag_servidor_publico"},
]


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
