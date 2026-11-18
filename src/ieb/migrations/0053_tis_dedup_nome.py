from django.db import migrations
from django.db.models import Count, Max, Sum


def _recalcular_area(Area, area_id):
    """Espelha signals.recalcular_area — apps.get_model() retorna modelos
    históricos, que não disparam os receivers de m2m_changed conectados ao
    modelo real, então o total precisa ser recomputado manualmente aqui."""
    area = Area.objects.get(pk=area_id)
    if area.ha_restrito is not None:
        total_ha = area.ha_restrito
    else:
        total_ha = 0
        for campo in ('tis', 'ucs', 'pas', 'tucs'):
            total_ha += getattr(area, campo).aggregate(s=Sum('area'))['s'] or 0
    Area.objects.filter(pk=area_id).update(total_ha=total_ha)


def _recalcular_areas_protegidas(AreasProtegidas, ap_id):
    """Espelha signals.recalcular_areas_protegidas — mesmo motivo do
    _recalcular_area: o modelo histórico não dispara os receivers reais."""
    ap = AreasProtegidas.objects.get(pk=ap_id)
    total_tis = ap.tis.count()
    total_ucs = ap.ucs.count()
    total_pas = ap.pas.count()
    total_tucs = ap.tucs.count()
    total_ha = 0
    for campo in ('tis', 'ucs', 'pas', 'tucs'):
        total_ha += getattr(ap, campo).aggregate(s=Sum('area'))['s'] or 0
    AreasProtegidas.objects.filter(pk=ap_id).update(
        total_tis=total_tis,
        total_ucs=total_ucs,
        total_pas=total_pas,
        total_tucs=total_tucs,
        total=total_tis + total_ucs + total_pas + total_tucs,
        total_ha=total_ha,
    )


def dedup_tis_nome(apps, schema_editor):
    TIs = apps.get_model('ieb', 'TIs')
    Aldeia = apps.get_model('ieb', 'Aldeia')
    TIsIGATI = apps.get_model('ieb', 'TIsIGATI')
    ProjetoTI = apps.get_model('ieb', 'ProjetoTI')
    AtividadeTI = apps.get_model('ieb', 'AtividadeTI')
    Area = apps.get_model('ieb', 'Area')
    AreasProtegidas = apps.get_model('ieb', 'AreasProtegidas')
    Plano = apps.get_model('ieb', 'Plano')

    grupos = (
        TIs.objects.values('nome')
        .annotate(total=Count('id'), max_id=Max('id'))
        .filter(total__gt=1)
    )

    for grupo in grupos:
        nome = grupo['nome']
        canonical_id = grupo['max_id']
        duplicatas = list(
            TIs.objects.filter(nome=nome).exclude(id=canonical_id)
        )

        areas_afetadas = set()
        areas_protegidas_afetadas = set()

        for ti_dup in duplicatas:
            Aldeia.objects.filter(tis=ti_dup).update(tis_id=canonical_id)

            # TIsIGATI — unique_together: (igati, tis)
            igatis_na_canonical = set(
                TIsIGATI.objects.filter(tis_id=canonical_id).values_list('igati_id', flat=True)
            )
            TIsIGATI.objects.filter(
                tis=ti_dup, igati_id__in=igatis_na_canonical
            ).delete()
            TIsIGATI.objects.filter(tis=ti_dup).update(tis_id=canonical_id)

            # ProjetoTI — unique_together: (tis, projeto)
            projetos_na_canonical = set(
                ProjetoTI.objects.filter(tis_id=canonical_id).values_list('projeto_id', flat=True)
            )
            ProjetoTI.objects.filter(
                tis=ti_dup, projeto_id__in=projetos_na_canonical
            ).delete()
            ProjetoTI.objects.filter(tis=ti_dup).update(tis_id=canonical_id)

            # AtividadeTI — unique_together: (atividade, ti)
            atividades_na_canonical = set(
                AtividadeTI.objects.filter(ti_id=canonical_id).values_list('atividade_id', flat=True)
            )
            AtividadeTI.objects.filter(
                ti=ti_dup, atividade_id__in=atividades_na_canonical
            ).delete()
            AtividadeTI.objects.filter(ti=ti_dup).update(ti_id=canonical_id)

            # M2M — adicionar canonical no lugar da duplicata; a remoção do
            # vínculo com a duplicata acontece via cascade ao deletar ti_dup
            for area in Area.objects.filter(tis=ti_dup):
                area.tis.add(canonical_id)
                areas_afetadas.add(area.pk)
            for ap in AreasProtegidas.objects.filter(tis=ti_dup):
                ap.tis.add(canonical_id)
                areas_protegidas_afetadas.add(ap.pk)
            for plano in Plano.objects.filter(tis=ti_dup):
                plano.tis.add(canonical_id)

            ti_dup.delete()

        # Recalcular agregados só depois do delete: até lá a duplicata ainda
        # está no M2M e inflaria a soma (signals reais não disparam aqui
        # porque apps.get_model() retorna modelos históricos)
        for area_id in areas_afetadas:
            _recalcular_area(Area, area_id)
        for ap_id in areas_protegidas_afetadas:
            _recalcular_areas_protegidas(AreasProtegidas, ap_id)


class Migration(migrations.Migration):

    dependencies = [
        ('ieb', '0052_tis_geom_tis_regiao'),
    ]

    operations = [
        migrations.RunPython(dedup_tis_nome, migrations.RunPython.noop),
    ]
