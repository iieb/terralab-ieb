"""Utilidades compartilhadas entre submódulos de models."""

from django.db import models


def _satellite_constraints(model_name):
    """Constraints comuns a todos os modelos satélite de AtividadeRegistro."""
    return [
        models.CheckConstraint(
            check=~models.Q(
                indicador__isnull=False,
                indicador_financiador__isnull=False,
            ),
            name=f'{model_name}_single_fk',
        ),
        models.UniqueConstraint(
            fields=['atividade_registro', 'indicador'],
            condition=models.Q(indicador__isnull=False),
            name=f'{model_name}_unique_indicador',
        ),
        models.UniqueConstraint(
            fields=['atividade_registro', 'indicador_financiador'],
            condition=models.Q(indicador_financiador__isnull=False),
            name=f'{model_name}_unique_ind_fin',
        ),
    ]
