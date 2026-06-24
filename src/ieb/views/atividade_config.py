from ..models import (
    FOCO_CHOICES,
    REDE_TIPO_CHOICES,
    Plano,
    TIs,
    UC,
    PA,
    TUC,
)


def _build_indicadores_config():
    """Retorna o dict completo de indicadores_config para o form v2.

    Chamado por _render_form_v2_para_criacao, edição v1 e edição v2.
    Fonte única para evitar divergência entre views.
    """
    _foco_options = [{"value": v, "label": l} for v, l in FOCO_CHOICES]
    _fundo_tipo_options = [{"value": v, "label": l} for v, l in [
        ('publico', 'Público'), ('privado', 'Privado'),
        ('internacional', 'Internacional'), ('misto', 'Misto'),
    ]]
    tis_list = list(TIs.objects.values('id', 'nome', 'area'))
    ucs_list = list(UC.objects.values('id', 'nome', 'area'))
    pas_list = list(PA.objects.values('id', 'nome', 'area'))
    tucs_list = list(TUC.objects.values('id', 'nome', 'area'))

    return {
        "pessoas": [
            {"name": "total_pessoas", "type": "number", "label": "Total de Pessoas"},
            {"name": "homens", "type": "number", "label": "Homens", "desag_key": "desag_homens"},
            {"name": "mulheres", "type": "number", "label": "Mulheres", "desag_key": "desag_mulheres"},
            {"name": "jovens", "type": "number", "label": "Jovens", "desag_key": "desag_jovens"},
            {"name": "pct_indigenas", "type": "number", "label": "Indígenas", "placeholder": "Nº efetivo de indígenas", "desag_key": "desag_pct_indigenas"},
            {"name": "pct_extrativistas", "type": "number", "label": "Extrativistas", "placeholder": "Nº efetivo de extrativistas", "desag_key": "desag_pct_extrativistas"},
            {"name": "pct_quilombolas", "type": "number", "label": "Quilombolas", "placeholder": "Nº efetivo de quilombolas", "desag_key": "desag_pct_quilombolas"},
            {"name": "servidor_publico", "type": "number", "label": "Servidor Público", "desag_key": "desag_servidor_publico"},
            {"name": "foco", "type": "select", "label": "Foco", "options": _foco_options, "desag_key": "tem_foco"},
        ],
        "organizacoes": [
            {"name": "total_organizacoes", "type": "number", "label": "Total de Organizações"},
            {"name": "org_sociedade_civil", "type": "number", "label": "Sociedade Civil", "desag_key": "desag_org_sc"},
            {"name": "org_indigenas", "type": "number", "label": "Org. Indígenas", "desag_key": "desag_org_indigenas"},
            {"name": "org_extrativistas", "type": "number", "label": "Extrativistas", "desag_key": "desag_org_ext"},
            {"name": "org_governo", "type": "number", "label": "Governo", "desag_key": "desag_org_governo"},
            {"name": "foco", "type": "select", "label": "Foco", "options": _foco_options, "desag_key": "tem_foco"},
        ],
        "area": [
            {"name": "ha_restrito", "type": "number", "label": "Área restrita (ha)", "step": "0.01", "mode": "restrito"},
            {"name": "tis", "type": "checkbox", "label": "TIs", "options": [{'value': t['id'], 'label': t['nome'], 'area': t.get('area') or 0} for t in tis_list], "desag_key": "desag_ti", "mode": "direto"},
            {"name": "ucs", "type": "checkbox", "label": "UCs", "options": [{'value': u['id'], 'label': u['nome'], 'area': u.get('area') or 0} for u in ucs_list], "desag_key": "desag_uc", "mode": "direto"},
            {"name": "pas", "type": "checkbox", "label": "PAs", "options": [{'value': p['id'], 'label': p['nome'], 'area': p.get('area') or 0} for p in pas_list], "desag_key": "desag_pa", "mode": "direto"},
            {"name": "tucs", "type": "checkbox", "label": "TUCs", "options": [{'value': t['id'], 'label': t['nome'], 'area': t.get('area') or 0} for t in tucs_list], "desag_key": "desag_tuc", "mode": "direto"},
        ],
        "fundos": [
            {"name": "quantidade", "type": "number", "label": "Quantidade"},
            {"name": "valor_total", "type": "number", "label": "Valor Total (R$)", "step": "0.01"},
            {"name": "tipo", "type": "select", "label": "Tipo do Fundo", "options": _fundo_tipo_options},
        ],
        "planos": [],
    }


def _build_indicadores_config_legado(tis_list, ucs_list, pas_list, tucs_list, parcerias, produtos, contratos, leis):
    _foco_options = [{"value": v, "label": l} for v, l in FOCO_CHOICES]
    return {
        "pessoas": [
            {"name": "total_pessoas", "type": "number", "label": "Total de Pessoas"},
            {"name": "homens", "type": "number", "label": "Homens", "desag_key": "desag_homens"},
            {"name": "mulheres", "type": "number", "label": "Mulheres", "desag_key": "desag_mulheres"},
            {"name": "jovens", "type": "number", "label": "Jovens", "desag_key": "desag_jovens"},
            {"name": "pct_indigenas", "type": "number", "label": "Indígenas", "desag_key": "desag_pct_indigenas"},
            {"name": "pct_extrativistas", "type": "number", "label": "Extrativistas", "desag_key": "desag_pct_extrativistas"},
            {"name": "pct_quilombolas", "type": "number", "label": "Quilombolas", "desag_key": "desag_pct_quilombolas"},
            {"name": "servidor_publico", "type": "number", "label": "Servidor Público", "desag_key": "desag_servidor_publico"},
            {"name": "foco", "type": "select", "label": "Foco", "options": _foco_options, "desag_key": "tem_foco"},
        ],
        "organizacoes": [
            {"name": "total_organizacoes", "type": "number", "label": "Total de Organizações"},
            {"name": "org_sociedade_civil", "type": "number", "label": "Sociedade Civil", "desag_key": "desag_org_sc"},
            {"name": "org_indigenas", "type": "number", "label": "Org. Indígenas", "desag_key": "desag_org_indigenas"},
            {"name": "org_extrativistas", "type": "number", "label": "Org. Extrativistas", "desag_key": "desag_org_extrativistas"},
            {"name": "org_governo", "type": "number", "label": "Governo", "desag_key": "desag_org_governo"},
            {"name": "foco", "type": "select", "label": "Foco", "options": _foco_options, "desag_key": "tem_foco"},
        ],
        "area": [
            {"name": "ha_restrito", "type": "number", "label": "Área restrita (ha)", "step": "0.01"},
            {"name": "tis", "type": "checkbox", "label": "TIs", "options": [{'value': t.id, 'label': t.nome} for t in tis_list], "desag_key": "desag_ti"},
            {"name": "ucs", "type": "checkbox", "label": "UCs", "options": [{'value': u.id, 'label': u.nome} for u in ucs_list], "desag_key": "desag_uc"},
            {"name": "pas", "type": "checkbox", "label": "PAs", "options": [{'value': p.id, 'label': p.nome} for p in pas_list], "desag_key": "desag_pa"},
            {"name": "tucs", "type": "checkbox", "label": "TUCs", "options": [{'value': t.id, 'label': t.nome} for t in tucs_list], "desag_key": "desag_tuc"},
        ],
        "areas_protegidas": [
            {"name": "tis", "type": "checkbox", "label": "TIs", "options": [{'value': t.id, 'label': t.nome} for t in tis_list], "desag_key": "desag_ti"},
            {"name": "ucs", "type": "checkbox", "label": "UCs", "options": [{'value': u.id, 'label': u.nome} for u in ucs_list], "desag_key": "desag_uc"},
            {"name": "pas", "type": "checkbox", "label": "PAs", "options": [{'value': p.id, 'label': p.nome} for p in pas_list], "desag_key": "desag_pa"},
            {"name": "tucs", "type": "checkbox", "label": "TUCs", "options": [{'value': t.id, 'label': t.nome} for t in tucs_list], "desag_key": "desag_tuc"},
        ],
        "eventos": [
            {"name": "formacoes", "type": "number", "label": "Formações", "desag_key": "desag_formacoes"},
            {"name": "seminarios", "type": "number", "label": "Seminários", "desag_key": "desag_seminarios"},
            {"name": "encontros", "type": "number", "label": "Encontros", "desag_key": "desag_encontros"},
            {"name": "reunioes", "type": "number", "label": "Reuniões", "desag_key": "desag_reunioes"},
            {"name": "participantes", "type": "number", "label": "Participantes", "desag_key": "desag_participantes"},
        ],
        "redes": [
            {"name": "nome", "type": "text", "label": "Nome da Rede"},
            {"name": "tipo", "type": "select", "label": "Tipo", "options": [{"value": v, "label": l} for v, l in REDE_TIPO_CHOICES]},
            {"name": "quantidade", "type": "number", "label": "Quantidade"},
        ],
        "pequenos_projetos": [
            {"name": "quantidade", "type": "number", "label": "Quantidade"},
            {"name": "tipo", "type": "text", "label": "Tipo"},
            {"name": "tema", "type": "text", "label": "Tema"},
            {"name": "valor_total", "type": "number", "label": "Valor Total (R$)", "step": "0.01"},
        ],
        "fundos": [
            {"name": "quantidade", "type": "number", "label": "Quantidade"},
            {"name": "valor_total", "type": "number", "label": "Valor Total (R$)", "step": "0.01"},
            {"name": "tipo", "type": "text", "label": "Tipo"},
        ],
        "leis_politicas": [
            {"name": "leis", "type": "checkbox", "label": "Leis", "options": [{'value': l.id, 'label': str(l)} for l in leis]},
        ],
        "planos": [
            {"name": "situacao_nova", "type": "select", "label": "Situação após esta atividade",
             "options": [{"value": s, "label": l} for s, l in Plano.SITUACAO_CHOICES]},
        ],
        "parcerias": [
            {"name": "parcerias", "type": "checkbox", "label": "Parcerias", "options": [{'value': p.id, 'label': f"{p.nome} - {p.tipo}"} for p in parcerias]},
        ],
        "produtos": [
            {"name": "produtos", "type": "checkbox", "label": "Produtos", "options": [{'value': p.id, 'label': p.nome} for p in produtos]},
        ],
        "contratos": [
            {"name": "contratos", "type": "checkbox", "label": "Contratos", "options": [{'value': c.id, 'label': str(c)} for c in contratos]},
        ],
        "mobilizados": [
            {"name": "valor_mobilizado", "type": "number", "label": "Valor Mobilizado"},
            {"name": "tipo_apoio", "type": "select", "label": "Tipo de Apoio", "options": [
                {"value": "Contribuição em dinheiro", "label": "Contribuição em dinheiro"},
                {"value": "Voluntariado", "label": "Voluntariado"},
                {"value": "Doação do tempo dos funcionários", "label": "Doação do tempo dos funcionários"},
                {"value": "Doação de suprimentos, equipamentos", "label": "Doação de suprimentos, equipamentos"},
                {"value": "Propriedade intelectual", "label": "Propriedade intelectual"},
            ]},
            {"name": "fonte_apoio", "type": "select", "label": "Fonte de Apoio", "options": [
                {"value": "Renda proveniente da atividades/projeto", "label": "Renda proveniente da atividades/projeto"},
                {"value": "Empresas", "label": "Empresas"},
                {"value": "Fundação privada", "label": "Fundação privada"},
                {"value": "Outros doadores (incluindo multilaterais)", "label": "Outros doadores (incluindo multilaterais)"},
                {"value": "Outras organizações sem fins lucrativos", "label": "Outras organizações sem fins lucrativos"},
                {"value": "Indivíduo de alta renda/Investidor anjo", "label": "Indivíduo de alta renda/Investidor anjo"},
                {"value": "OUTRO (especifique)", "label": "OUTRO (especifique)"},
            ]},
        ],
    }
