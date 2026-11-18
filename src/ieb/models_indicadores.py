from django.db import models

from .models_projetos import Financiador, Atividade
from .models_registros import AtividadeRegistro
from .models_areas import Area, AreasProtegidas
from .models_resultados import (
    Pessoas, Organizacoes, Evento, Rede, PequenoProjeto, Fundo, Leis,
    FOCO_CHOICES,
)
from .models_produtos import (
    Planos, Parcerias, Mobilizados, Produtos, Contratos,
)


# GESTÃO DE PROJETOS - INDICADORES/METAS/REGISTROS

INDICADOR_TIPO_CHOICES = [
    ('pessoas',           'Pessoas'),
    ('organizacoes',      'Organizações'),
    ('area',              'Área'),
    ('areas_protegidas',  'Áreas Protegidas'),
    ('eventos',           'Eventos'),
    ('planos',            'Planos'),
    ('parcerias',         'Parcerias'),
    ('mobilizados',       'Recursos Mobilizados'),
    ('produtos',          'Produtos'),
    ('contratos',         'Contratos'),
    ('redes',             'Redes'),
    ('pequenos_projetos', 'Pequenos Projetos'),
    ('fundos',            'Fundos'),
    ('leis_politicas',    'Leis e Políticas'),
]

SCORE_PLANO = {
    'em desenvolvimento': 1,
    'proposto':           2,
    'adotado':            3,
    'em implementacao':   4,
    'implementado':       5,
}


class Indicador(models.Model):
    TIPO_CHOICES = INDICADOR_TIPO_CHOICES

    nome = models.CharField(max_length=255)
    codigo = models.CharField(max_length=255)
    descricao = models.CharField(max_length=255)
    reporte = models.CharField(max_length=255)
    tipo = models.CharField(max_length=30, choices=INDICADOR_TIPO_CHOICES, default='pessoas')

    # Desagregações — Pessoas
    desag_homens            = models.BooleanField(default=False, verbose_name='Homens')
    desag_mulheres          = models.BooleanField(default=False, verbose_name='Mulheres')
    desag_jovens            = models.BooleanField(default=False, verbose_name='Jovens')
    desag_pct               = models.BooleanField(default=False, verbose_name='PCT (grupo)')
    desag_pct_indigenas     = models.BooleanField(default=False, verbose_name='PCT — Indígenas')
    desag_pct_extrativistas = models.BooleanField(default=False, verbose_name='PCT — Extrativistas')
    desag_pct_quilombolas   = models.BooleanField(default=False, verbose_name='PCT — Quilombolas')
    desag_servidor_publico  = models.BooleanField(default=False, verbose_name='Servidor Público')
    tem_foco                = models.BooleanField(default=False, verbose_name='Coletar foco da ação')

    # Desagregações — Organizações
    desag_org_sc            = models.BooleanField(default=False, verbose_name='Sociedade Civil')
    desag_org_indigenas     = models.BooleanField(default=False, verbose_name='Org. Indígenas')
    desag_org_extrativistas = models.BooleanField(default=False, verbose_name='Org. Extrativistas')
    desag_org_governo       = models.BooleanField(default=False, verbose_name='Governo')

    # Desagregações — Área (modos)
    desag_restrito = models.BooleanField(default=False, verbose_name='Área Restrita (HA manual)')
    desag_direto   = models.BooleanField(default=False, verbose_name='Área Direta (M2M → soma HA)')
    desag_indireto = models.BooleanField(default=False, verbose_name='Área Indireta (M2M → soma HA)')

    # Desagregações — Seletores de área protegida (área direto/indireto + áreas protegidas)
    desag_ti  = models.BooleanField(default=False, verbose_name='Terra Indígena (TI)')
    desag_uc  = models.BooleanField(default=False, verbose_name='Unidade de Conservação (UC)')
    desag_pa  = models.BooleanField(default=False, verbose_name='Projeto de Assentamento (PA)')
    desag_tuc = models.BooleanField(default=False, verbose_name='Território de Uso Comum (TUC)')

    # Desagregações — Eventos
    desag_formacoes     = models.BooleanField(default=False, verbose_name='Formações')
    desag_seminarios    = models.BooleanField(default=False, verbose_name='Seminários')
    desag_encontros     = models.BooleanField(default=False, verbose_name='Encontros')
    desag_reunioes      = models.BooleanField(default=False, verbose_name='Reuniões')
    desag_participantes = models.BooleanField(default=False, verbose_name='Registrar participantes')

    def __str__(self):
        return self.nome


class IndicadorFinanciador(models.Model):
    financiador = models.ForeignKey(
        Financiador, on_delete=models.CASCADE,
        related_name='indicadores_proprios',
        verbose_name='Financiador',
    )
    nome      = models.CharField(max_length=255)
    codigo    = models.CharField(max_length=255, blank=True)
    descricao = models.CharField(max_length=255, blank=True)
    reporte   = models.CharField(max_length=255, blank=True)
    tipo      = models.CharField(max_length=30, choices=INDICADOR_TIPO_CHOICES, default='pessoas')
    equivalente_ieb = models.ForeignKey(
        'Indicador', on_delete=models.SET_NULL, null=True, blank=True,
        verbose_name='Indicador IEB equivalente',
        help_text=(
            'Quando preenchido, os resultados deste indicador de financiador '
            'sao contabilizados tambem no indicador IEB equivalente.'
        ),
    )

    # Desagregações — Pessoas
    desag_homens            = models.BooleanField(default=False, verbose_name='Homens')
    desag_mulheres          = models.BooleanField(default=False, verbose_name='Mulheres')
    desag_jovens            = models.BooleanField(default=False, verbose_name='Jovens')
    desag_pct               = models.BooleanField(default=False, verbose_name='PCT (grupo)')
    desag_pct_indigenas     = models.BooleanField(default=False, verbose_name='PCT — Indígenas')
    desag_pct_extrativistas = models.BooleanField(default=False, verbose_name='PCT — Extrativistas')
    desag_pct_quilombolas   = models.BooleanField(default=False, verbose_name='PCT — Quilombolas')
    desag_servidor_publico  = models.BooleanField(default=False, verbose_name='Servidor Público')
    tem_foco                = models.BooleanField(default=False, verbose_name='Coletar foco da ação')

    # Desagregações — Organizações
    desag_org_sc            = models.BooleanField(default=False, verbose_name='Sociedade Civil')
    desag_org_indigenas     = models.BooleanField(default=False, verbose_name='Org. Indígenas')
    desag_org_extrativistas = models.BooleanField(default=False, verbose_name='Org. Extrativistas')
    desag_org_governo       = models.BooleanField(default=False, verbose_name='Governo')

    # Desagregações — Área (modos)
    desag_restrito = models.BooleanField(default=False, verbose_name='Área Restrita (HA manual)')
    desag_direto   = models.BooleanField(default=False, verbose_name='Área Direta (M2M → soma HA)')
    desag_indireto = models.BooleanField(default=False, verbose_name='Área Indireta (M2M → soma HA)')

    # Desagregações — Seletores de área protegida
    desag_ti  = models.BooleanField(default=False, verbose_name='Terra Indígena (TI)')
    desag_uc  = models.BooleanField(default=False, verbose_name='Unidade de Conservação (UC)')
    desag_pa  = models.BooleanField(default=False, verbose_name='Projeto de Assentamento (PA)')
    desag_tuc = models.BooleanField(default=False, verbose_name='Território de Uso Comum (TUC)')

    # Desagregações — Eventos
    desag_formacoes     = models.BooleanField(default=False, verbose_name='Formações')
    desag_seminarios    = models.BooleanField(default=False, verbose_name='Seminários')
    desag_encontros     = models.BooleanField(default=False, verbose_name='Encontros')
    desag_reunioes      = models.BooleanField(default=False, verbose_name='Reuniões')
    desag_participantes = models.BooleanField(default=False, verbose_name='Registrar participantes')

    class Meta:
        verbose_name = 'Indicador de Financiador'
        verbose_name_plural = 'Indicadores de Financiadores'

    def __str__(self):
        return f"{self.financiador.sigla} — {self.nome}"


class Meta(models.Model):
    atividade   = models.ForeignKey(Atividade, on_delete=models.CASCADE)
    indicador   = models.ForeignKey(Indicador, on_delete=models.CASCADE)
    base        = models.FloatField()
    meta        = models.FloatField()
    data        = models.DateField(verbose_name='Prazo / Fim do período')
    data_inicio = models.DateField(null=True, blank=True, verbose_name='Início do período de apuração')

    def __str__(self):
        return f"{self.atividade.codigo} - {self.indicador.nome} - {self.base} - {self.meta}"

    @property
    def realizado(self):
        """Uso pontual (detalhe de uma Meta). Para listagens, usar anotação na queryset.

        Rascunhos e registros com `deleted_at` preenchido não contam.
        """
        from django.db.models import Sum
        registros = AtividadeRegistro.objects.filter(
            atividade=self.atividade,
            status=AtividadeRegistro.STATUS_FINALIZADO,
        )
        if self.data_inicio:
            registros = registros.filter(data_inicio__gte=self.data_inicio, data_inicio__lte=self.data)
        tipo = self.indicador.tipo
        SUM_MAP = {
            'pessoas':           (Pessoas,        'total_pessoas'),
            'organizacoes':      (Organizacoes,   'total_organizacoes'),
            'area':              (Area,            'total_ha'),
            'areas_protegidas':  (AreasProtegidas, 'total'),
            'eventos':           (Evento,          'total'),
            'redes':             (Rede,            'quantidade'),
            'pequenos_projetos': (PequenoProjeto,  'quantidade'),
            'fundos':            (Fundo,           'quantidade'),
            'leis_politicas':    (Leis,            'total_leis'),
            'parcerias':         (Parcerias,       'total_parcerias'),
            'mobilizados':       (Mobilizados,     'valor_mobilizado'),
            'produtos':          (Produtos,        'total_produtos'),
        }
        COUNT_MAP = {
            'contratos': Contratos,
        }
        valor_direto = 0
        if tipo in SUM_MAP:
            Model, field = SUM_MAP[tipo]
            result = Model.objects.filter(
                atividade_registro__in=registros, indicador=self.indicador
            ).aggregate(total=Sum(field))
            valor_direto = result['total'] or 0
        elif tipo in COUNT_MAP:
            valor_direto = COUNT_MAP[tipo].objects.filter(
                atividade_registro__in=registros, indicador=self.indicador
            ).count()
        elif tipo == 'planos':
            valor_direto = Planos.objects.filter(
                atividade_registro__in=registros,
                indicador=self.indicador,
            ).count()

        valor_financiadores = 0
        for fin in IndicadorFinanciador.objects.filter(equivalente_ieb=self.indicador):
            fin_tipo = fin.tipo
            if fin_tipo in SUM_MAP:
                Model, field = SUM_MAP[fin_tipo]
                result = Model.objects.filter(
                    atividade_registro__in=registros,
                    indicador_financiador=fin,
                ).aggregate(total=Sum(field))
                valor_financiadores += result['total'] or 0
            elif fin_tipo in COUNT_MAP:
                valor_financiadores += COUNT_MAP[fin_tipo].objects.filter(
                    atividade_registro__in=registros,
                    indicador_financiador=fin,
                ).count()

        return valor_direto + valor_financiadores

    @property
    def percentual(self):
        return round((self.realizado / self.meta) * 100, 1) if self.meta else 0

    class Meta:
        constraints = [
            models.CheckConstraint(
                check=models.Q(data_inicio__isnull=True) | models.Q(data__gte=models.F('data_inicio')),
                name='%(class)s_data_gte_data_inicio',
            ),
        ]


class MetaFinanciador(models.Model):
    atividade             = models.ForeignKey(Atividade, on_delete=models.CASCADE, related_name='metas_financiador')
    indicador_financiador = models.ForeignKey(IndicadorFinanciador, on_delete=models.CASCADE, related_name='metas')
    base        = models.FloatField()
    meta        = models.FloatField()
    data        = models.DateField(verbose_name='Prazo / Fim do período')
    data_inicio = models.DateField(null=True, blank=True, verbose_name='Início do período de apuração')

    def __str__(self):
        return f"{self.atividade.codigo} - {self.indicador_financiador.nome}"

    @property
    def realizado(self):
        from django.db.models import Sum
        tipo = self.indicador_financiador.tipo
        registros = AtividadeRegistro.objects.filter(
            atividade=self.atividade,
            status=AtividadeRegistro.STATUS_FINALIZADO,
        )
        if self.data_inicio:
            registros = registros.filter(data_inicio__gte=self.data_inicio, data_inicio__lte=self.data)
        SUM_MAP = {
            'pessoas':           (Pessoas,        'total_pessoas'),
            'organizacoes':      (Organizacoes,   'total_organizacoes'),
            'area':              (Area,            'total_ha'),
            'areas_protegidas':  (AreasProtegidas, 'total'),
            'eventos':           (Evento,          'total'),
            'redes':             (Rede,            'quantidade'),
            'pequenos_projetos': (PequenoProjeto,  'quantidade'),
            'fundos':            (Fundo,           'quantidade'),
            'leis_politicas':    (Leis,            'total_leis'),
            'parcerias':         (Parcerias,       'total_parcerias'),
            'mobilizados':       (Mobilizados,     'valor_mobilizado'),
            'produtos':          (Produtos,        'total_produtos'),
        }
        COUNT_MAP = {
            'contratos': Contratos,
        }
        if tipo in SUM_MAP:
            Model, field = SUM_MAP[tipo]
            result = Model.objects.filter(
                atividade_registro__in=registros,
                indicador_financiador=self.indicador_financiador
            ).aggregate(total=Sum(field))
            return result['total'] or 0
        elif tipo in COUNT_MAP:
            return COUNT_MAP[tipo].objects.filter(
                atividade_registro__in=registros,
                indicador_financiador=self.indicador_financiador
            ).count()
        elif tipo == 'planos':
            ultimo = Planos.objects.filter(
                atividade_registro__atividade=self.atividade,
                indicador_financiador=self.indicador_financiador
            ).select_related('plano').order_by('-pk').first()
            if not ultimo or not ultimo.plano:
                return 0
            return SCORE_PLANO.get(ultimo.plano.situacao, 0)
        return 0

    @property
    def percentual(self):
        return round((self.realizado / self.meta) * 100, 1) if self.meta else 0

    class Meta:
        constraints = [
            models.CheckConstraint(
                check=models.Q(data_inicio__isnull=True) | models.Q(data__gte=models.F('data_inicio')),
                name='%(class)s_data_gte_data_inicio',
            ),
        ]


class FocoAtividadeConfig(models.Model):
    """Configura qual foco usar para cada atividade.

    Substitui o select manual de foco removido em D09a.
    Se nao houver config para a atividade, usa 'soc_civil' como fallback.
    """
    atividade = models.OneToOneField(
        Atividade, on_delete=models.CASCADE,
        verbose_name='Atividade',
    )
    foco = models.CharField(
        max_length=20, choices=FOCO_CHOICES,
        verbose_name='Foco',
    )

    def __str__(self):
        return f'{self.atividade.codigo} -> {self.get_foco_display()}'

    class Meta:
        verbose_name = 'Configuracao de Foco por Atividade'
        verbose_name_plural = 'Configuracoes de Foco por Atividade'


