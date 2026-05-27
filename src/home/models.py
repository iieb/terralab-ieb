from django.db import models
from django.conf import settings

from wagtail.models import Page
from wagtail.fields import StreamField
from wagtail import blocks
from wagtail.admin.panels import FieldPanel


# ──────────────────────────────────────────────────────────────────────────────
# Blocks reutilizáveis
# ──────────────────────────────────────────────────────────────────────────────

class ActionCardBlock(blocks.StructBlock):
    """Card de acesso rápido — título, descrição, URL e botão."""
    titulo      = blocks.CharBlock(label='Título')
    descricao   = blocks.TextBlock(label='Descrição', required=False)
    url_name    = blocks.CharBlock(
        label='URL Django',
        help_text='Nome da URL Django (ex: atividade_registro_v2, monitoramento_registros)',
    )
    texto_botao = blocks.CharBlock(label='Texto do botão', default='Acessar')
    destaque    = blocks.BooleanBlock(label='Card em destaque (maior)', required=False)

    class Meta:
        icon = 'link'
        label = 'Card de Acesso'
        template = 'home/blocks/action_card.html'


class CardSectionBlock(blocks.StructBlock):
    """Seção com título e grade de cards."""
    titulo_secao = blocks.CharBlock(label='Título da seção', required=False)
    cards        = blocks.ListBlock(ActionCardBlock(), label='Cards')

    class Meta:
        icon = 'grip'
        label = 'Seção de Cards'
        template = 'home/blocks/card_section.html'


class SecondaryLinkBlock(blocks.StructBlock):
    """Link de acesso secundário (aparece na seção de ferramentas)."""
    label        = blocks.CharBlock(label='Rótulo')
    url_name     = blocks.CharBlock(label='URL Django')
    apenas_staff = blocks.BooleanBlock(
        label='Exibir apenas para gestores (staff)',
        required=False,
        default=False,
    )

    class Meta:
        icon = 'link'
        label = 'Link Secundário'
        template = 'home/blocks/secondary_link.html'


# ──────────────────────────────────────────────────────────────────────────────
# Página inicial
# ──────────────────────────────────────────────────────────────────────────────

class HomePage(Page):
    """
    Página inicial do sistema TerraLab IEB.
    Editável via Wagtail Admin em /cms/.
    Acesso restrito a usuários autenticados.
    """
    subtitulo = models.CharField(
        max_length=255,
        blank=True,
        verbose_name='Subtítulo',
        help_text='Linha de apoio exibida abaixo do título (ex: "Sistema de Monitoramento…")',
    )
    body = StreamField([
        ('secao_cards',     CardSectionBlock()),
        ('link_secundario', SecondaryLinkBlock()),
        ('texto_livre',     blocks.RichTextBlock(
            label='Texto livre',
            features=['h2', 'h3', 'bold', 'italic', 'link', 'ul', 'ol'],
        )),
    ], use_json_field=True, blank=True, verbose_name='Conteúdo')

    content_panels = Page.content_panels + [
        FieldPanel('subtitulo'),
        FieldPanel('body'),
    ]

    # Só permite uma página raiz — sem subpáginas por padrão
    parent_page_types  = ['wagtailcore.Page']
    subpage_types      = []
    max_count          = 1  # uma única homepage no site

    def serve(self, request):
        """Garante que apenas usuários autenticados acessam a homepage."""
        if not request.user.is_authenticated:
            from django.shortcuts import redirect
            login_url = getattr(settings, 'LOGIN_URL', '/accounts/login/')
            return redirect(f'{login_url}?next=/')
        return super().serve(request)

    def get_context(self, request, *args, **kwargs):
        context = super().get_context(request, *args, **kwargs)
        # Contagem geral de registros
        try:
            from ieb.models import AtividadeRegistro
            context['total_registros'] = AtividadeRegistro.objects.count()
        except Exception:
            context['total_registros'] = None
        return context

    class Meta:
        verbose_name        = 'Página Inicial'
        verbose_name_plural = 'Páginas Iniciais'
