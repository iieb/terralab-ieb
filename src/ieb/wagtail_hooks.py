"""
Wagtail hooks para o app ieb.

Registra AtividadeRegistro como Snippet para edição narrativa
via Wagtail Admin (/cms/). A criação de registros continua
exclusivamente pelo formulário de campo (/ieb/atividade_registro/v2/).
"""
from wagtail.snippets.models import register_snippet
from wagtail.snippets.views.snippets import SnippetViewSet
from wagtail.admin.panels import FieldPanel, MultiFieldPanel

from .models import AtividadeRegistro


class AtividadeRegistroViewSet(SnippetViewSet):
    """
    Interface de edição narrativa para registros de atividade.

    Exibe campos de identificação como somente-leitura e permite
    editar apenas os campos narrativos (descricao, desafios, propostas,
    sucesso, melhores_praticas, comentarios).

    Histórico de versões (RevisionMixin) será adicionado ao implementar
    o issue #25.

    Controle de edição por permissão será configurado ao implementar
    o issue #26.
    """
    model       = AtividadeRegistro
    icon        = 'doc-full'
    menu_label  = 'Registros de Atividade'
    menu_order  = 200
    add_to_admin_menu = True

    list_display  = ['__str__', 'data_inicio', 'projeto', 'atividade']
    search_fields = ['descricao', 'desafios', 'propostas', 'sucesso', 'melhores_praticas']
    list_filter   = ['projeto']

    panels = [
        # Campos estruturais — somente leitura
        MultiFieldPanel([
            FieldPanel('projeto',    read_only=True),
            FieldPanel('componente', read_only=True),
            FieldPanel('atividade',  read_only=True),
            FieldPanel('data_inicio', read_only=True),
            FieldPanel('data_final',  read_only=True),
            FieldPanel('local',       read_only=True),
        ], heading='Identificação (somente leitura)'),

        # Campos narrativos — editáveis
        MultiFieldPanel([
            FieldPanel('descricao'),
            FieldPanel('desafios'),
            FieldPanel('propostas'),
            FieldPanel('sucesso'),
            FieldPanel('melhores_praticas'),
            FieldPanel('comentarios'),
        ], heading='Narrativa (editável)'),
    ]


register_snippet(AtividadeRegistroViewSet)
