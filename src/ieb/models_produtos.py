from django.db import models
from django.conf import settings

from .models_registros import AtividadeRegistro
from .models_utils import _satellite_constraints
from .models_movimento import TIs, Indigena


class Plano(models.Model):
    TIPO_CHOICES = [
        ('PGTA',                   'PGTA'),
        ('Plano de Adaptação',     'Plano de Adaptação'),
        ('Plano de Manejo',        'Plano de Manejo'),
        ('Plano de Enfrentamento', 'Plano de Enfrentamento'),
        ('Plano de Diagnóstico',   'Plano de Diagnóstico'),
        ('Outro',                  'Outro'),
    ]

    SITUACAO_CHOICES = [
        ('em desenvolvimento', 'Em Desenvolvimento'),
        ('proposto',           'Proposto'),
        ('adotado',            'Adotado'),
        ('em implementacao',   'Em Implementação'),
        ('implementado',       'Implementado'),
    ]

    nome = models.CharField(max_length=255)
    tipo = models.CharField(max_length=255, choices=TIPO_CHOICES)
    situacao = models.CharField(max_length=255, choices=SITUACAO_CHOICES)
    tis = models.ManyToManyField(TIs, related_name='planos', blank=True,
                                  verbose_name='Terras Indígenas')

    class Meta:
        verbose_name = 'Plano (catálogo)'
        verbose_name_plural = 'Planos (catálogo)'

    def __str__(self):
        return f"{self.nome} - {self.tipo} - {self.situacao}"

class Planos(models.Model):
    atividade_registro    = models.ForeignKey(AtividadeRegistro, on_delete=models.CASCADE)
    indicador             = models.ForeignKey('Indicador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_set')
    indicador_financiador = models.ForeignKey('IndicadorFinanciador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_fin_set')
    plano = models.ForeignKey(
        'Plano', on_delete=models.SET_NULL,
        null=True, blank=True, related_name='registros',
        verbose_name='Plano',
    )
    situacao_anterior = models.CharField(
        max_length=255, choices=Plano.SITUACAO_CHOICES,
        blank=True, editable=False
    )
    situacao_nova = models.CharField(
        max_length=255, choices=Plano.SITUACAO_CHOICES,
        blank=True, default=''
    )

    class Meta:
        verbose_name = 'Registro de plano'
        verbose_name_plural = 'Registros de plano'
        constraints = _satellite_constraints('planos')

    def save(self, *args, **kwargs):
        """Propaga situacao_nova para Plano.situacao e cria PlanoHistorico.

        Decisão D1-B (2026-06-15): o registro de atividade é autoritativo.
        Quando o usuário salva um registro indicando uma nova situação do
        plano, essa situação propaga para o catálogo (Plano.situacao) e
        um PlanoHistorico é criado para auditoria.

        A view anterior /atualizar_situacao_plano/ era código morto (nenhum
        JS a chamava) e foi removida em T3.
        """
        is_new = self._state.adding
        if is_new and self.plano_id and self.situacao_nova:
            # Capturar situacao_anterior ANTES do save do satélite.
            # select_for_update() previne race condition no audit trail:
            # duas escritas concorrentes para o mesmo Plano serializam
            # em vez de cada uma gravar a mesma situacao_anterior.
            # Os callers (_salvar_rascunho, _atividade_registro_process)
            # já rodam em transaction.atomic(), requisito do lock.
            self.situacao_anterior = Plano.objects.select_for_update().get(
                pk=self.plano_id
            ).situacao
        super().save(*args, **kwargs)
        # Propagar para o catálogo e criar histórico
        # self.plano pode ser None se FK SET_NULL (plano deletado)
        if (is_new and self.plano_id and self.plano is not None
                and self.situacao_nova):
            if self.situacao_anterior != self.situacao_nova:
                self.plano.situacao = self.situacao_nova
                self.plano.save(update_fields=['situacao'])
                PlanoHistorico.objects.create(
                    plano=self.plano,
                    situacao_anterior=self.situacao_anterior,
                    situacao_nova=self.situacao_nova,
                    usuario=self.atividade_registro.usuario,
                )

    def __str__(self):
        nome = self.plano.nome if self.plano else '?'
        return f"{self.atividade_registro} — {nome}: {self.situacao_anterior} → {self.situacao_nova}"


class PlanoHistorico(models.Model):
    plano = models.ForeignKey(Plano, on_delete=models.CASCADE)
    situacao_anterior = models.CharField(max_length=255, choices=Plano.SITUACAO_CHOICES)
    situacao_nova = models.CharField(max_length=255, choices=Plano.SITUACAO_CHOICES)
    data_alteracao = models.DateTimeField(auto_now_add=True)
    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL,
        null=True, blank=True, verbose_name='Usuario',
    )

    def __str__(self):
        return f"{self.plano.nome} - Alteração de {self.situacao_anterior} para {self.situacao_nova} em {self.data_alteracao}"
    
# PARCERIAS
PARCERIA_TIPO_CHOICES = [
    ('governo_federal',            'Governo Federal'),
    ('governo_estadual_municipal', 'Governo Estadual / Municipal'),
    ('osc_ong',                    'OSC / ONG'),
    ('organizacao_internacional',  'Organização Internacional'),
    ('inst_ensino',                'Instituição de Ensino'),
    ('inst_pesquisa',              'Instituição de Pesquisa'),
]

class Parceria(models.Model):
    nome = models.CharField(max_length=255)
    tipo = models.CharField(max_length=50, choices=PARCERIA_TIPO_CHOICES, blank=True)

    def __str__(self):
        return self.nome


class Parcerias(models.Model):
    atividade_registro    = models.ForeignKey(AtividadeRegistro, on_delete=models.CASCADE)
    indicador             = models.ForeignKey('Indicador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_set')
    indicador_financiador = models.ForeignKey('IndicadorFinanciador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_fin_set')
    parcerias             = models.ManyToManyField(Parceria, related_name='parcerias')
    total_parcerias                  = models.PositiveIntegerField(default=0, editable=False)
    total_governo_federal            = models.PositiveIntegerField(default=0, editable=False)
    total_governo_estadual_municipal = models.PositiveIntegerField(default=0, editable=False)
    total_osc_ong                    = models.PositiveIntegerField(default=0, editable=False)
    total_organizacao_internacional  = models.PositiveIntegerField(default=0, editable=False)
    total_inst_ensino                = models.PositiveIntegerField(default=0, editable=False)
    total_inst_pesquisa              = models.PositiveIntegerField(default=0, editable=False)

    class Meta:
        constraints = _satellite_constraints('parcerias')

    def __str__(self):
        return f"{self.atividade_registro} - {self.total_parcerias} parcerias"
    
# MOBILIZADOS

class Mobilizados(models.Model):
    atividade_registro = models.ForeignKey(AtividadeRegistro, on_delete=models.CASCADE)
    indicador = models.ForeignKey('Indicador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_set')
    indicador_financiador = models.ForeignKey('IndicadorFinanciador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_fin_set')
    valor_mobilizado = models.DecimalField(max_digits=12, decimal_places=2)
    tipo_apoio = models.CharField(max_length=255, choices=[
        ('Contribuição em dinheiro', 'Contribuição em dinheiro'),
        ('Voluntariado', 'Voluntariado'),
        ('Doação do tempo dos funcionários', 'Doação do tempo dos funcionários'),
        ('Doação de suprimentos, equipamentos', 'Doação de suprimentos, equipamentos'),
        ('Propriedade intelectual', 'Propriedade intelectual'),
    ])
    fonte_apoio = models.CharField(max_length=255, choices=[
        ('Renda proveniente da atividades/projeto', 'Renda proveniente da atividades/projeto'),
        ('Empresas', 'Empresas'),
        ('Fundação privada', 'Fundação privada'),
        ('Outros doadores (incluindo multilaterais)', 'Outros doadores (incluindo multilaterais)'),
        ('Outras organizações sem fins lucrativos', 'Outras organizações sem fins lucrativos'),
        ('Indivíduo de alta renda/Investidor anjo', 'Indivíduo de alta renda/Investidor anjo'),
        ('OUTRO (especifique)', 'OUTRO (especifique)'),
    ])

    class Meta:
        verbose_name = 'Mobilizado'
        verbose_name_plural = 'Mobilizados'
        constraints = _satellite_constraints('mobilizados') + [
            models.CheckConstraint(
                check=models.Q(valor_mobilizado__gt=0),
                name='valor_mobilizado_positive',
            ),
        ]

    def __str__(self):
        return f"Mobilizado - Valor: {self.valor_mobilizado}"

# PRODUTOS
PRODUTO_TIPO_CHOICES = [
    ('revista',        'Revista'),
    ('boletim',        'Boletim'),
    ('livro',          'Livro'),
    ('sistematizacao', 'Sistematização de Experiências'),
    ('nota_tecnica',   'Nota Técnica'),
    ('relatorio',      'Relatório'),
    ('cartilha',       'Cartilha'),
]

class Produto(models.Model):
    nome = models.CharField(max_length=100)
    tipo = models.CharField(max_length=30, choices=PRODUTO_TIPO_CHOICES, blank=True)

    def __str__(self):
        return self.nome


class Produtos(models.Model):
    atividade_registro    = models.ForeignKey(AtividadeRegistro, on_delete=models.CASCADE)
    indicador             = models.ForeignKey('Indicador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_set')
    indicador_financiador = models.ForeignKey('IndicadorFinanciador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_fin_set')
    produtos              = models.ManyToManyField(Produto, related_name='produtos')
    total_produtos        = models.PositiveIntegerField(default=0, editable=False)
    total_revistas        = models.PositiveIntegerField(default=0, editable=False)
    total_boletins        = models.PositiveIntegerField(default=0, editable=False)
    total_livros          = models.PositiveIntegerField(default=0, editable=False)
    total_sistematizacoes = models.PositiveIntegerField(default=0, editable=False)
    total_notas_tecnicas  = models.PositiveIntegerField(default=0, editable=False)
    total_relatorios      = models.PositiveIntegerField(default=0, editable=False)
    total_cartilhas       = models.PositiveIntegerField(default=0, editable=False)

    class Meta:
        constraints = _satellite_constraints('produtos')

    def __str__(self):
        return f"{self.atividade_registro} - {self.total_produtos} produtos"
    
# CONTRATOS
class Contrato(models.Model):
    ESTADO_CHOICES = [
        ('alinhamento_realizado', 'Alinhamento Realizado'),
        ('em_desenvolvimento',    'Contrato em Desenvolvimento'),
        ('assinado',              'Contrato Assinado'),
    ]

    nome   = models.CharField(max_length=100)
    estado = models.CharField(max_length=30, choices=ESTADO_CHOICES, default='alinhamento_realizado')
    valor  = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True,
                                 verbose_name='Valor do contrato (R$)')
    produtos = models.ManyToManyField(Produto, related_name='contratos')

    def __str__(self):
        produtos_nomes = ', '.join([p.nome for p in self.produtos.all()])
        return f"{self.nome} - {self.get_estado_display()} - Produtos: {produtos_nomes}"


class Contratos(models.Model):
    atividade_registro    = models.ForeignKey(AtividadeRegistro, on_delete=models.CASCADE)
    indicador             = models.ForeignKey('Indicador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_set')
    indicador_financiador = models.ForeignKey('IndicadorFinanciador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_fin_set')
    contratos   = models.ManyToManyField(Contrato, related_name='contratos_registro')
    valor_total = models.DecimalField(max_digits=15, decimal_places=2, default=0, editable=False)

    class Meta:
        constraints = _satellite_constraints('contratos')

    def __str__(self):
        return f"{self.atividade_registro} - {self.contratos.count()} contratos"
# MODELOS E OUTROS REGISTROS
class Modelo(models.Model):
    nome = models.CharField(max_length=255)

    class Meta:
        verbose_name = 'Modelo'
        verbose_name_plural = 'Modelos'

    def __str__(self):
        return self.nome
    
class AtividadeRegistroModelo(models.Model):
    atividade_registro = models.ForeignKey(AtividadeRegistro, on_delete=models.CASCADE)
    indicador = models.ForeignKey('Indicador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_set')
    indicador_financiador = models.ForeignKey('IndicadorFinanciador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_fin_set')
    modelo = models.ForeignKey(Modelo, on_delete=models.CASCADE)
    status = models.CharField(
        max_length=50,
        choices=[
            ('Em desenvolvimento/proposto', 'Em desenvolvimento/proposto'),
            ('Implementação ativa', 'Implementação ativa'),
            ('Difundido (modelo adotado em outro lugar)', 'Difundido (modelo adotado em outro lugar)'),
        ],
        verbose_name='Status do Modelo'
    )

    class Meta:
        verbose_name = 'Atividade Registro Modelo'
        verbose_name_plural = 'Atividades Registro Modelos'
        constraints = _satellite_constraints('atividaderegistromodelo')

    def __str__(self):
        return f"{self.atividade_registro} - {self.modelo} - {self.status}"

# FORMAÇÃO INDÍGENA
class FormacaoIndigena(models.Model):
    formacao = models.CharField(max_length=255)
    indigena = models.ForeignKey(Indigena, on_delete=models.CASCADE)

    def __str__(self):
        return self.formacao

# POLÍTICA PÚBLICA INDÍGENA

## FUNAI

