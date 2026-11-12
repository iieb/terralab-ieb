from django.db import models
from django.conf import settings

from .models_movimento import OIsLocal, OIsRegional, TIs


class Financiador(models.Model):
    nome = models.CharField(max_length=255)
    sigla = models.CharField(max_length=255, unique=True)

    def __str__(self):
        return self.sigla


class Instituicao(models.Model):
    nome = models.CharField(max_length=255)
    sigla = models.CharField(max_length=255)

    def __str__(self):
        return self.nome


class Equipe(models.Model):
    nome = models.CharField(max_length=255)
    cargo = models.CharField(max_length=255)
    cpf = models.CharField(max_length=255)
    instituicao = models.ForeignKey(Instituicao, on_delete=models.CASCADE)

    def __str__(self):
        return f"{self.nome} - {self.instituicao}"


class MembroEquipe(models.Model):
    """Vincula um User do Django a uma Equipe (pessoa física) da organização.

    Um User pode estar vinculado a no máximo uma Equipe (vinculo 1:1).
    Permite derivar equipe_projeto automaticamente no registro de atividade
    a partir de request.user.membroequipe.equipe.
    """
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='membroequipe',
    )
    equipe = models.ForeignKey(Equipe, on_delete=models.PROTECT)
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"{self.user.username} → {self.equipe}"

# GESTÃO DE PROJETOS - PROGRAMAS / PROJETOS / COMPONENTES / ATIVIDADES / EQUIPE

class Programa(models.Model):
    """Área temática institucional que agrupa Projetos estrategicamente.
    Distinto de AreaTematica, que classifica Atividades individualmente."""
    nome = models.CharField(max_length=255)
    sigla = models.CharField(max_length=50, unique=True)
    descricao = models.TextField(blank=True)
    ativo = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'Programa'
        verbose_name_plural = 'Programas'
        ordering = ['sigla']

    def __str__(self):
        return self.sigla


class Projeto(models.Model):
    nome = models.CharField(max_length=255)
    nome_fant = models.CharField(max_length=255)
    programas = models.ManyToManyField(
        Programa, related_name='projetos', blank=True,
        verbose_name='Programas'
    )
    financiadores = models.ManyToManyField(
        Financiador, related_name='projetos', blank=True,
        verbose_name='Financiadores'
    )
    projeto_pai = models.ForeignKey(
        'self', on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name='subprojetos',
        verbose_name='Projeto pai'
    )

    def __str__(self):
        if self.projeto_pai_id:
            return f"{self.projeto_pai.nome_fant} / {self.nome_fant}"
        return self.nome_fant


class Componente(models.Model):
    nome = models.CharField(max_length=255)
    codigo = models.CharField(max_length=255)
    projeto = models.ForeignKey(Projeto, on_delete=models.CASCADE)
    instituicao = models.ForeignKey(Instituicao, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('projeto', 'codigo')

    def __str__(self):
        return f"Componente {self.codigo}: {self.nome}"


class Atividade(models.Model):
    nome = models.CharField(max_length=255)
    codigo = models.CharField(max_length=255)
    descricao = models.CharField(max_length=255)
    componente = models.ForeignKey(Componente, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('componente', 'codigo')

    def __str__(self):
        return f"Atividade {self.codigo}: {self.nome}"


class EquipeProjeto(models.Model):
    equipe = models.ForeignKey(Equipe, on_delete=models.CASCADE)
    projeto = models.ForeignKey(Projeto, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('equipe', 'projeto')

    def __str__(self):
        return f"{self.equipe.nome} - {self.equipe.instituicao}"


class ProjetoOI(models.Model):
    oilocal = models.ForeignKey(OIsLocal, on_delete=models.CASCADE)
    projeto = models.ForeignKey(Projeto, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('oilocal', 'projeto')

    def __str__(self):
        return f"{self.oilocal.nome} - {self.projeto.nome}"


class ProjetoTI(models.Model):
    tis = models.ForeignKey(TIs, on_delete=models.CASCADE)
    projeto = models.ForeignKey(Projeto, on_delete=models.CASCADE)

    class Meta:
        unique_together = ('tis', 'projeto')

    def __str__(self):
        return f"{self.tis.nome} - {self.projeto.nome}"


class ProjetoIndicador(models.Model):
    projeto = models.ForeignKey(Projeto, on_delete=models.CASCADE, related_name='projeto_indicadores')
    indicador = models.ForeignKey('Indicador', on_delete=models.CASCADE, related_name='projeto_indicadores')

    class Meta:
        unique_together = ('projeto', 'indicador')
        verbose_name = 'Indicador do Projeto'
        verbose_name_plural = 'Indicadores do Projeto'

    def __str__(self):
        return f"{self.projeto.nome_fant} — {self.indicador.nome}"


class ProjetoIndicadorFin(models.Model):
    projeto               = models.ForeignKey(Projeto, on_delete=models.CASCADE, related_name='projeto_indicadores_fin')
    indicador_financiador = models.ForeignKey('IndicadorFinanciador', on_delete=models.CASCADE, related_name='projeto_indicadores_fin')

    class Meta:
        unique_together = ('projeto', 'indicador_financiador')
        verbose_name = 'Indicador de Financiador do Projeto'
        verbose_name_plural = 'Indicadores de Financiadores do Projeto'

    def __str__(self):
        return f"{self.projeto.nome_fant} — {self.indicador_financiador}"


# GESTÃO DE PROJETOS - ÁREAS TEMÁTICAS E VÍNCULOS DE ATIVIDADE

class AreaTematica(models.Model):
    nome = models.CharField(max_length=255)
    descricao = models.TextField(blank=True)

    class Meta:
        verbose_name = 'Área Temática'
        verbose_name_plural = 'Áreas Temáticas'

    def __str__(self):
        return self.nome


class Subatividade(models.Model):
    nome = models.CharField(max_length=255)
    codigo = models.CharField(max_length=255)
    descricao = models.CharField(max_length=255)
    atividade = models.ForeignKey(Atividade, on_delete=models.CASCADE, related_name='subatividades')

    class Meta:
        unique_together = ('atividade', 'codigo')

    def __str__(self):
        return f"Subatividade {self.codigo}: {self.nome}"


class AtividadeAreaTematica(models.Model):
    atividade = models.ForeignKey(Atividade, on_delete=models.CASCADE, related_name='areas_tematicas')
    area_tematica = models.ForeignKey(AreaTematica, on_delete=models.CASCADE, related_name='atividades')

    class Meta:
        unique_together = ('atividade', 'area_tematica')
        verbose_name = 'Área Temática da Atividade'
        verbose_name_plural = 'Áreas Temáticas das Atividades'

    def __str__(self):
        return f"{self.atividade.codigo} — {self.area_tematica.nome}"


class AtividadeOILocal(models.Model):
    atividade = models.ForeignKey(Atividade, on_delete=models.CASCADE, related_name='ois_locais')
    oilocal = models.ForeignKey(OIsLocal, on_delete=models.CASCADE, related_name='atividades')

    class Meta:
        unique_together = ('atividade', 'oilocal')
        verbose_name = 'OI Local da Atividade'
        verbose_name_plural = 'OIs Locais das Atividades'

    def __str__(self):
        return f"{self.atividade.codigo} — {self.oilocal.nome}"


class AtividadeOIRegional(models.Model):
    atividade = models.ForeignKey(Atividade, on_delete=models.CASCADE, related_name='ois_regionais')
    oiregional = models.ForeignKey(OIsRegional, on_delete=models.CASCADE, related_name='atividades')

    class Meta:
        unique_together = ('atividade', 'oiregional')
        verbose_name = 'OI Regional da Atividade'
        verbose_name_plural = 'OIs Regionais das Atividades'

    def __str__(self):
        return f"{self.atividade.codigo} — {self.oiregional.ois_reg}"


class AtividadeTI(models.Model):
    atividade = models.ForeignKey(Atividade, on_delete=models.CASCADE, related_name='tis')
    ti = models.ForeignKey(TIs, on_delete=models.CASCADE, related_name='atividades')

    class Meta:
        unique_together = ('atividade', 'ti')
        verbose_name = 'Terra Indígena da Atividade'
        verbose_name_plural = 'Terras Indígenas das Atividades'

    def __str__(self):
        return f"{self.atividade.codigo} — {self.ti.nome}"


