"""
App cms — Conteúdo Editorial

Contém modelos para gestão de conteúdo narrativo e comunicação.
Scaffolding inicial: PecaComunicacao pronta para receber views/templates
quando o issue #27 for implementado.
"""
from django.db import models

from wagtail.models import DraftStateMixin, RevisionMixin
from wagtail.fields import StreamField
from wagtail import blocks
from wagtail.embeds.blocks import EmbedBlock
from wagtail.images.blocks import ImageChooserBlock
from wagtail.documents.blocks import DocumentChooserBlock
from wagtail.snippets.models import register_snippet
from wagtail.admin.panels import FieldPanel, MultiFieldPanel
from taggit.managers import TaggableManager


@register_snippet
class PecaComunicacao(DraftStateMixin, RevisionMixin, models.Model):
    """
    Peça de comunicação institucional: boletins, histórias de impacto,
    notas técnicas, relatórios narrativos.

    Suporta rich text, imagens gerenciadas (wagtailimages), documentos
    (wagtaildocs) e embed de vídeo. Versionamento automático via RevisionMixin.

    Views e templates serão adicionados ao implementar o issue #27.
    """
    titulo = models.CharField(max_length=255, verbose_name='Título')
    data   = models.DateField(verbose_name='Data de publicação')
    projeto = models.ForeignKey(
        'ieb.Projeto',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='pecas_comunicacao',
        verbose_name='Projeto relacionado',
    )
    conteudo = StreamField([
        ('texto',     blocks.RichTextBlock(
            label='Texto rico',
            features=['h2', 'h3', 'bold', 'italic', 'link', 'ul', 'ol', 'image'],
        )),
        ('imagem',    ImageChooserBlock(label='Imagem')),
        ('documento', DocumentChooserBlock(label='Documento')),
        ('video',     EmbedBlock(label='Vídeo (URL YouTube/Vimeo)')),
        ('citacao',   blocks.BlockQuoteBlock(label='Citação')),
    ], use_json_field=True, blank=True, verbose_name='Conteúdo')

    tags = TaggableManager(blank=True, verbose_name='Tags')

    # Wagtail Admin panels
    panels = [
        MultiFieldPanel([
            FieldPanel('titulo'),
            FieldPanel('data'),
            FieldPanel('projeto'),
            FieldPanel('tags'),
        ], heading='Identificação'),
        FieldPanel('conteudo'),
    ]

    def __str__(self):
        return f'{self.titulo} ({self.data})'

    class Meta:
        verbose_name        = 'Peça de Comunicação'
        verbose_name_plural = 'Peças de Comunicação'
        ordering            = ['-data']
