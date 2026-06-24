"""Helpers de processamento de formulário: equipe, anexos, instance builder."""

import logging

from django.core.exceptions import ObjectDoesNotExist

from ..models import (
    EquipeProjeto, MembroEquipe,
    AtividadeRegistroFoto, AtividadeRegistroListaPresenca,
)

logger = logging.getLogger(__name__)


def _derivar_equipe_projeto_do_usuario(user, projeto):
    """Tenta derivar equipe_projeto a partir do vínculo User→Equipe do user.

    Retorna o primeiro EquipeProjeto (junção Equipe×Projeto) do user
    que bate com o projeto do registro, ou None se:
    - user não tem MembroEquipe vinculado
    - a Equipe do user não está em nenhum EquipeProjeto desse projeto
    - a EquipeProjeto do user é None
    """
    if user is None or projeto is None:
        return None
    try:
        membro = user.membroequipe
    except ObjectDoesNotExist:
        return None
    return membro.equipe.equipeprojeto_set.filter(projeto=projeto).first()


FIELD_STEP = {
    'projeto': 1, 'componente': 1, 'atividade': 1, 'subatividade': 1,
    'equipe_projeto': 1, 'data_inicio': 1, 'data_final': 1, 'local': 1,
    'descricao': 2, 'fotos': 2, 'lista_presenca': 2, 'equipe_adicional': 2,
    'email_organizacao': 3,
}


def _first_error_step(form, erros_indicadores=None):
    """Retorna a step do primeiro erro, considerando erros de indicadores."""
    for field_name in form.errors:
        return FIELD_STEP.get(field_name, 1)
    if erros_indicadores:
        return 3  # Indicadores é step 3
    return 1


def _equipes_projeto_from_usuarios_adicionais(projeto_id, user_ids):
    """Converte Django User IDs selecionados no modal para EquipeProjeto."""
    ids = [uid for uid in user_ids if uid]
    if not projeto_id or not ids:
        return EquipeProjeto.objects.none()

    return (
        EquipeProjeto.objects
        .select_related('equipe', 'equipe__instituicao')
        .filter(
            projeto_id=projeto_id,
            equipe__membroequipe__user_id__in=ids,
        )
        .distinct()
    )


def _aplicar_usuarios_adicionais(registro, post_data):
    """Aplica seleção nova do modal em AtividadeRegistro.equipe_adicional."""
    usuarios_adicionais_ids = post_data.getlist('usuarios_adicionais')
    if usuarios_adicionais_ids:
        registro.equipe_adicional.set(
            _equipes_projeto_from_usuarios_adicionais(
                registro.projeto_id,
                usuarios_adicionais_ids,
            )
        )


def _salvar_anexos_atividade(registro, files):
    """Persiste fotos e listas de presença enviadas no request.

    Se PIL.UnidentifiedImageError for levantado por um arquivo inválido,
    o erro é logado e o arquivo é pulado — a transação não é abortada.
    """
    for foto in files.getlist('fotos'):
        try:
            AtividadeRegistroFoto.objects.create(
                atividade_registro=registro, foto=foto
            )
        except Exception as exc:
            logger.warning(
                'P2-T4: erro ao salvar foto "%s" para registro %s: %s: %s',
                getattr(foto, 'name', '?'), registro.pk,
                type(exc).__name__, exc,
            )
    for lista in files.getlist('lista_presenca'):
        AtividadeRegistroListaPresenca.objects.create(
            atividade_registro=registro, arquivo=lista
        )


def _build_instance_from_form_data(form, user):
    """Monta uma instance de AtividadeRegistro a partir de form.data sem validação.

    Usado quando o form falha full_clean() e precisamos salvar um rascunho parcial.
    """
    from ..models import AtividadeRegistro
    instance = AtividadeRegistro()
    instance.usuario = user
    field_map = {
        'projeto': 'projeto_id',
        'componente': 'componente_id',
        'atividade': 'atividade_id',
        'subatividade': 'subatividade_id',
        'equipe_projeto': 'equipe_projeto_id',
        'subatividade_outro': 'subatividade_outro',
        'data_inicio': 'data_inicio',
        'data_final': 'data_final',
        'local': 'local',
        'descricao': 'descricao',
        'desafios': 'desafios',
        'propostas': 'propostas',
        'sucesso': 'sucesso',
        'melhores_praticas': 'melhores_praticas',
        'comentarios': 'comentarios',
        'email_organizacao': 'email_organizacao',
        'sem_controle_lista': 'sem_controle_lista',
    }
    data = form.data
    date_fields = {'data_inicio', 'data_final'}
    for form_field, attr in field_map.items():
        value = data.get(form_field, '')
        if value:
            # D06: 'outro' não é FK válida — pular atribuição de subatividade_id
            if form_field == 'subatividade' and value == 'outro':
                continue
            if form_field in date_fields:
                from datetime import date
                try:
                    value = date.fromisoformat(value)
                except (ValueError, TypeError):
                    continue
            setattr(instance, attr, value)
    return instance
