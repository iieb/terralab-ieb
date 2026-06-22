from django.db import models
from django.conf import settings
from django.core.exceptions import ValidationError

from .models_registros import AtividadeRegistro
from .models_utils import _satellite_constraints


FOCO_CHOICES = [
    ('soc_civil',           'Fortalecimento da sociedade civil'),
    ('gov_territorial',     'Governança Territorial e Ambiental'),
    ('defesa_direitos',     'Defesa de Direitos'),
    ('sociobiodiversidade', 'Economias da Sociobiodiversidade'),
]


# PESSOAS
class Pessoas(models.Model):
    atividade_registro    = models.ForeignKey(AtividadeRegistro, on_delete=models.CASCADE)
    indicador             = models.ForeignKey('Indicador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_set')
    indicador_financiador = models.ForeignKey('IndicadorFinanciador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_fin_set')
    total_pessoas         = models.PositiveIntegerField(default=0)
    homens                = models.PositiveIntegerField(null=True, blank=True)
    mulheres              = models.PositiveIntegerField(null=True, blank=True)
    jovens                = models.PositiveIntegerField(null=True, blank=True)
    pct_indigenas         = models.PositiveIntegerField(null=True, blank=True)
    pct_extrativistas     = models.PositiveIntegerField(null=True, blank=True)
    pct_quilombolas       = models.PositiveIntegerField(null=True, blank=True)
    servidor_publico      = models.PositiveIntegerField(null=True, blank=True)
    foco                  = models.CharField(max_length=20, choices=FOCO_CHOICES, blank=True)

    class Meta:
        constraints = _satellite_constraints('pessoas') + [
            models.CheckConstraint(
                check=models.Q(homens__lte=models.F('total_pessoas')) | models.Q(homens__isnull=True),
                name='pessoas_homens_lte_total',
            ),
            models.CheckConstraint(
                check=models.Q(mulheres__lte=models.F('total_pessoas')) | models.Q(mulheres__isnull=True),
                name='pessoas_mulheres_lte_total',
            ),
        ]

    def clean(self):
        super().clean()
        if not self.total_pessoas or self.total_pessoas <= 0:
            raise ValidationError(
                {'total_pessoas': 'Total de pessoas deve ser maior que zero'}
            )

        # Validação individual: cada campo opcional ≤ total_pessoas
        campos_validar = [
            ('homens', 'Homens'),
            ('mulheres', 'Mulheres'),
            ('jovens', 'Jovens'),
            ('pct_indigenas', 'Indígenas'),
            ('pct_extrativistas', 'Extrativistas'),
            ('pct_quilombolas', 'Quilombolas'),
            ('servidor_publico', 'Servidor Público'),
        ]
        for field_name, field_label in campos_validar:
            valor = getattr(self, field_name)
            if valor is not None and valor > self.total_pessoas:
                raise ValidationError({
                    field_name: f'{field_label} ({valor}) não pode exceder total de pessoas ({self.total_pessoas})'
                })

        if self.homens is not None and self.mulheres is not None:
            soma = self.homens + self.mulheres
            total = self.total_pessoas or 0
            if soma > total:
                raise ValidationError(
                    f'homens + mulheres não pode exceder total_pessoas '
                    f'(soma: {soma}, total: {total})'
                )
            if total and soma != total:
                raise ValidationError(
                    f'homens + mulheres deve ser igual a total_pessoas '
                    f'(soma: {soma}, total: {total})'
                )

    def __str__(self):
        return f"{self.atividade_registro} - {self.total_pessoas}"

# LEIS E POLÍTICAS
class Lei(models.Model):
    TIPO_CHOICES = [
        ('PGTA', 'PGTA'),
    ]
    
    SITUACAO_CHOICES = [
        ('em desenvolvimento', 'Em Desenvolvimento'),
        ('proposto', 'Proposto'),
        ('aprovado', 'Aprovado'),
        ('implementado', 'Implementado')
    ]

    nome = models.CharField(max_length=255)
    tipo = models.CharField(max_length=255, choices=TIPO_CHOICES)
    situacao = models.CharField(max_length=255, choices=SITUACAO_CHOICES)

    def __str__(self):
        return f"{self.nome} - {self.tipo} - {self.situacao}"

class Leis(models.Model):
    atividade_registro    = models.ForeignKey(AtividadeRegistro, on_delete=models.CASCADE)
    indicador             = models.ForeignKey('Indicador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_set')
    indicador_financiador = models.ForeignKey('IndicadorFinanciador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_fin_set')
    leis       = models.ManyToManyField(Lei, related_name='leis')
    total_leis = models.PositiveIntegerField(default=0, editable=False)
    total_em_desenvolvimento = models.PositiveIntegerField(default=0, editable=False)
    total_propostas          = models.PositiveIntegerField(default=0, editable=False)
    total_aprovadas          = models.PositiveIntegerField(default=0, editable=False)
    total_implementadas      = models.PositiveIntegerField(default=0, editable=False)

    class Meta:
        constraints = _satellite_constraints('leis')

    def __str__(self):
        return f"{self.atividade_registro} - {self.total_leis} leis"

class LeiHistorico(models.Model):
    lei = models.ForeignKey(Lei, on_delete=models.CASCADE)
    situacao_anterior = models.CharField(max_length=255, choices=Lei.SITUACAO_CHOICES)
    situacao_nova = models.CharField(max_length=255, choices=Lei.SITUACAO_CHOICES)
    data_alteracao = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, verbose_name='Usuario',
    )

    def __str__(self):
        return f"{self.lei.nome} - Alteração de {self.situacao_anterior} para {self.situacao_nova} em {self.data_alteracao}"
    
# ORGANIZAÇÕES
class Organizacoes(models.Model):
    atividade_registro    = models.ForeignKey(AtividadeRegistro, on_delete=models.CASCADE)
    indicador             = models.ForeignKey('Indicador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_set')
    indicador_financiador = models.ForeignKey('IndicadorFinanciador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_fin_set')
    total_organizacoes    = models.PositiveIntegerField(default=0)
    org_sociedade_civil   = models.PositiveIntegerField(null=True, blank=True, verbose_name='Sociedade Civil')
    org_indigenas         = models.PositiveIntegerField(null=True, blank=True, verbose_name='Org. Indígenas')
    org_extrativistas     = models.PositiveIntegerField(null=True, blank=True, verbose_name='Org. Extrativistas')
    org_governo           = models.PositiveIntegerField(null=True, blank=True, verbose_name='Governo')
    foco                  = models.CharField(max_length=20, choices=FOCO_CHOICES, blank=True)

    class Meta:
        constraints = _satellite_constraints('organizacoes') + [
            models.CheckConstraint(
                check=models.Q(org_sociedade_civil__lte=models.F('total_organizacoes')) | models.Q(org_sociedade_civil__isnull=True),
                name='org_sc_lte_total',
            ),
            models.CheckConstraint(
                check=models.Q(org_indigenas__lte=models.F('total_organizacoes')) | models.Q(org_indigenas__isnull=True),
                name='org_indigenas_lte_total',
            ),
            models.CheckConstraint(
                check=models.Q(org_extrativistas__lte=models.F('total_organizacoes')) | models.Q(org_extrativistas__isnull=True),
                name='org_extrativistas_lte_total',
            ),
            models.CheckConstraint(
                check=models.Q(org_governo__lte=models.F('total_organizacoes')) | models.Q(org_governo__isnull=True),
                name='org_governo_lte_total',
            ),
        ]

    def __str__(self):
        return f"{self.atividade_registro} - {self.total_organizacoes} organizações"

# EVENTOS
class Evento(models.Model):
    atividade_registro    = models.ForeignKey(AtividadeRegistro, on_delete=models.CASCADE)
    indicador             = models.ForeignKey('Indicador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_set')
    indicador_financiador = models.ForeignKey('IndicadorFinanciador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_fin_set')
    formacoes   = models.PositiveIntegerField(null=True, blank=True)
    seminarios  = models.PositiveIntegerField(null=True, blank=True)
    encontros   = models.PositiveIntegerField(null=True, blank=True)
    reunioes    = models.PositiveIntegerField(null=True, blank=True)
    participantes = models.PositiveIntegerField(null=True, blank=True)
    total       = models.PositiveIntegerField(default=0, editable=False)

    class Meta:
        constraints = _satellite_constraints('evento')

    def save(self, *args, **kwargs):
        self.total = sum((v or 0) for v in [self.formacoes, self.seminarios, self.encontros, self.reunioes])
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.atividade_registro} — {self.total} eventos"


# REDES
REDE_TIPO_CHOICES = [
    ('local',         'Local'),
    ('regional',      'Regional'),
    ('nacional',      'Nacional'),
    ('internacional', 'Internacional'),
]

class Rede(models.Model):
    atividade_registro    = models.ForeignKey(AtividadeRegistro, on_delete=models.CASCADE)
    indicador             = models.ForeignKey('Indicador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_set')
    indicador_financiador = models.ForeignKey('IndicadorFinanciador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_fin_set')
    nome       = models.CharField(max_length=255, blank=True)
    tipo       = models.CharField(max_length=50, choices=REDE_TIPO_CHOICES, blank=True)
    quantidade = models.PositiveIntegerField(default=1)

    class Meta:
        constraints = _satellite_constraints('rede')

    def __str__(self):
        return f"{self.atividade_registro} — {self.nome or self.tipo} ({self.quantidade})"


# PEQUENOS PROJETOS
class PequenoProjeto(models.Model):
    atividade_registro    = models.ForeignKey(AtividadeRegistro, on_delete=models.CASCADE)
    indicador             = models.ForeignKey('Indicador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_set')
    indicador_financiador = models.ForeignKey('IndicadorFinanciador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_fin_set')
    quantidade  = models.PositiveIntegerField(default=0)
    tipo        = models.CharField(max_length=100, blank=True)
    tema        = models.CharField(max_length=100, blank=True)
    valor_total = models.DecimalField(max_digits=15, decimal_places=2, default=0)

    class Meta:
        verbose_name = 'Pequeno Projeto'
        verbose_name_plural = 'Pequenos Projetos'
        constraints = _satellite_constraints('pequenoprojeto') + [
            models.CheckConstraint(
                check=models.Q(quantidade__gte=1),
                name='pequenoprojeto_quantidade_min_1',
            ),
        ]

    def __str__(self):
        return f"{self.atividade_registro} — {self.quantidade} pequenos projetos"


# FUNDOS
FUNDO_TIPO_CHOICES = [
    ('publico',       'Público'),
    ('privado',       'Privado'),
    ('internacional', 'Internacional'),
    ('misto',         'Misto'),
]

class Fundo(models.Model):
    atividade_registro    = models.ForeignKey(AtividadeRegistro, on_delete=models.CASCADE)
    indicador             = models.ForeignKey('Indicador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_set')
    indicador_financiador = models.ForeignKey('IndicadorFinanciador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_fin_set')
    quantidade  = models.PositiveIntegerField(default=1, blank=True)
    valor_total = models.DecimalField(max_digits=15, decimal_places=2, default=0)
    tipo        = models.CharField(max_length=50, choices=FUNDO_TIPO_CHOICES, blank=True)

    class Meta:
        constraints = _satellite_constraints('fundo')

    def __str__(self):
        return f"{self.atividade_registro} — {self.quantidade} fundos"


# PLANOS
