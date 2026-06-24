from django.db import models

from .models_registros import AtividadeRegistro
from .models_movimento import TIs
from .models_utils import _satellite_constraints


class UC(models.Model):
    nome = models.CharField(max_length=255)
    area = models.FloatField(default=0.0)

    class Meta:
        verbose_name = 'Unidade de Conservação'
        verbose_name_plural = 'Unidades de Conservação'

    def __str__(self):
        return self.nome


class PA(models.Model):
    nome = models.CharField(max_length=255)
    area = models.FloatField(default=0.0)

    class Meta:
        verbose_name = 'Projeto de Assentamento'
        verbose_name_plural = 'Projetos de Assentamento'

    def __str__(self):
        return self.nome


class TUC(models.Model):
    nome = models.CharField(max_length=255)
    area = models.FloatField(default=0.0)

    class Meta:
        verbose_name = 'Território de Uso Comum'
        verbose_name_plural = 'Territórios de Uso Comum'

    def __str__(self):
        return self.nome



# ÁREA (unifica AreaRestrito + AreaDireto + AreaGeral)
class Area(models.Model):
    atividade_registro    = models.ForeignKey(AtividadeRegistro, on_delete=models.CASCADE)
    indicador             = models.ForeignKey('Indicador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_set')
    indicador_financiador = models.ForeignKey('IndicadorFinanciador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_fin_set')
    # Modo restrito — HA manual
    ha_restrito = models.FloatField(null=True, blank=True)
    # Modos direto/indireto — seleção M2M + soma automática
    tis  = models.ManyToManyField(TIs,  blank=True, related_name='areas')
    ucs  = models.ManyToManyField(UC,   blank=True, related_name='areas')
    pas  = models.ManyToManyField(PA,   blank=True, related_name='areas')
    tucs = models.ManyToManyField(TUC,  blank=True, related_name='areas')
    total_ha = models.FloatField(default=0.0, editable=False)

    class Meta:
        constraints = _satellite_constraints('area')

    def save(self, *args, **kwargs):
        if not self.pk:
            super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.atividade_registro} — {self.total_ha} ha"


# ÁREAS PROTEGIDAS (conta unidades por tipo)
class AreasProtegidas(models.Model):
    atividade_registro    = models.ForeignKey(AtividadeRegistro, on_delete=models.CASCADE)
    indicador             = models.ForeignKey('Indicador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_set')
    indicador_financiador = models.ForeignKey('IndicadorFinanciador', on_delete=models.SET_NULL, null=True, blank=True, related_name='%(class)s_fin_set')
    tis  = models.ManyToManyField(TIs,  blank=True, related_name='areas_protegidas')
    ucs  = models.ManyToManyField(UC,   blank=True, related_name='areas_protegidas')
    pas  = models.ManyToManyField(PA,   blank=True, related_name='areas_protegidas')
    tucs = models.ManyToManyField(TUC,  blank=True, related_name='areas_protegidas')
    total_tis  = models.PositiveIntegerField(default=0, editable=False)
    total_ucs  = models.PositiveIntegerField(default=0, editable=False)
    total_pas  = models.PositiveIntegerField(default=0, editable=False)
    total_tucs = models.PositiveIntegerField(default=0, editable=False)
    total      = models.PositiveIntegerField(default=0, editable=False)
    total_ha   = models.FloatField(default=0.0, editable=False)

    class Meta:
        verbose_name = 'Áreas Protegidas'
        verbose_name_plural = 'Áreas Protegidas'
        constraints = _satellite_constraints('areasprotegidas')

    def save(self, *args, **kwargs):
        if not self.pk:
            super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.atividade_registro} — {self.total} áreas protegidas"
    
