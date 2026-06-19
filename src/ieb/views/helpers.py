import unicodedata
import re
import os
from io import BytesIO
from decimal import Decimal, InvalidOperation

from django.shortcuts import get_object_or_404
from django.db import transaction
from django.template.loader import render_to_string
from django.core.mail import send_mail, EmailMessage
from django.core.mail.backends.smtp import EmailBackend
from django.core.exceptions import ObjectDoesNotExist
from django.conf import settings
from django.contrib.auth import get_user_model
from xhtml2pdf import pisa

from ..models import (
    Programa, Projeto, Componente, Atividade, EquipeProjeto,
    Indicador, IndicadorFinanciador, Meta, MetaFinanciador,
    AtividadeRegistro, AtividadeRegistroFoto, AtividadeRegistroListaPresenca,
    MembroEquipe, Instituicao,
    Pessoas, Organizacoes, Area, AreasProtegidas, Evento, Rede, PequenoProjeto, Fundo,
    Leis, Planos, Parceria, Parcerias, Plano, PlanoHistorico,
    TIs, UC, PA, TUC,
    Produtos, Produto, Contrato, Contratos,
    Lei, LeiHistorico, Mobilizados, Modelo, AtividadeRegistroModelo,
    FOCO_CHOICES,
    REDE_TIPO_CHOICES,
    INDICADOR_TIPO_CHOICES,
)

import logging
logger = logging.getLogger(__name__)

def normalize_string(s):
    # Remover acentos e caracteres especiais
    s = unicodedata.normalize('NFD', s)
    s = s.encode('ascii', 'ignore').decode('utf-8')
    # Converter para minúsculas e substituir espaços por underscores
    s = re.sub(r'\s+', '_', s.lower())
    return s


def gerar_pdf(template_src, context_dict):
    # Adiciona 'request': None ao contexto para que os blocos {% if request %} não sejam renderizados
    context_dict.update({'request': None})

    template_str = render_to_string(template_src, context_dict)
    result = BytesIO()

    # Cria o PDF a partir do HTML renderizado
    pdf = pisa.CreatePDF(BytesIO(template_str.encode("utf-8")), dest=result)

    # Verifica se o PDF foi criado com sucesso
    if not pdf.err:
        return result.getvalue()  # Retorna o conteúdo do PDF
    return None

def enviar_email_notificacao(atividade_registro_id, email_organizacao):
    atividade_registro = AtividadeRegistro.objects.get(id=atividade_registro_id)

    pdf_context = {
        'atividade_registro': atividade_registro,
        'fotos': atividade_registro.fotos_set.all(),
        'listas_presenca': atividade_registro.listas_presenca_set.all(),
        'pessoas': Pessoas.objects.filter(atividade_registro=atividade_registro),
        'organizacoes': Organizacoes.objects.filter(atividade_registro=atividade_registro),
        'area': Area.objects.filter(atividade_registro=atividade_registro),
        'areas_protegidas': AreasProtegidas.objects.filter(atividade_registro=atividade_registro),
        'eventos': Evento.objects.filter(atividade_registro=atividade_registro),
        'fundos': Fundo.objects.filter(atividade_registro=atividade_registro),
        'parcerias': Parcerias.objects.filter(atividade_registro=atividade_registro).first(),
        'planos': Planos.objects.filter(atividade_registro=atividade_registro).select_related('plano'),
        'produtos': Produtos.objects.filter(atividade_registro=atividade_registro).first(),
        'contratos': Contratos.objects.filter(atividade_registro=atividade_registro).first(),
        'leis': Leis.objects.filter(atividade_registro=atividade_registro).first(),
        'mobilizados': Mobilizados.objects.filter(atividade_registro=atividade_registro).first(),
        'modelos': AtividadeRegistroModelo.objects.filter(atividade_registro=atividade_registro).select_related('modelo'),
    }

    pdf_content = gerar_pdf('atividade_registro_pdf.html', pdf_context)

    if pdf_content is None:
        print("Erro ao gerar o PDF do relatório.")
        return

    # Configurar o backend SMTP explicitamente
    backend = EmailBackend(
        host=settings.EMAIL_HOST,
        port=settings.EMAIL_PORT,
        username=settings.EMAIL_HOST_USER,
        password=settings.EMAIL_HOST_PASSWORD,
        use_tls=settings.EMAIL_USE_TLS,
        fail_silently=False,
    )

    # Construir a mensagem de e-mail
    subject = 'Novo Registro de Atividade'
    message = f"""
    Um novo registro de atividade foi feito:

    Projeto: {atividade_registro.projeto}
    Atividade: {atividade_registro.atividade}
    Data de Início: {atividade_registro.data_inicio}
    Data Final: {atividade_registro.data_final}
    Descrição: {atividade_registro.descricao}
    Local: {atividade_registro.local}

    Em anexo está o relatório detalhado em PDF.

    Por favor, veja os detalhes no sistema.
    """

    # Definir destinatários (T7 — A1 v2 2026-06-10)
    # Email do form (campo email_organizacao) + MONITORING_EMAIL.
    # NOTA: A instituição/equipe_projeto/projeto não têm campo email no
    # schema atual. Quando forem adicionados (decisão 2026-06-10), basta
    # acrescentar `recipient_list.append(...)` aqui.
    recipient_list = []
    if email_organizacao:
        recipient_list.append(email_organizacao)
    if getattr(settings, 'MONITORING_EMAIL', None):
        recipient_list.append(settings.MONITORING_EMAIL)
    # Remover duplicatas
    recipient_list = list(dict.fromkeys(recipient_list))

    # Criar o email
    email = EmailMessage(
        subject=subject,
        body=message,
        from_email=settings.DEFAULT_FROM_EMAIL,
        to=recipient_list,
        connection=backend
    )

    # Montar nome do PDF
    def _slug(text):
        text = unicodedata.normalize('NFKD', str(text)).encode('ascii', 'ignore').decode('ascii')
        text = re.sub(r'[^\w]', '_', text)
        return re.sub(r'_+', '_', text).strip('_')

    ar = atividade_registro
    partes = [_slug(ar.projeto.nome_fant), _slug(ar.atividade.codigo)]
    if ar.subatividade:
        partes.append(_slug(ar.subatividade.codigo))
    partes.append(ar.data_inicio.strftime('%Y%m%d'))
    partes.append(_slug(ar.equipe_projeto.equipe.nome))
    pdf_filename = '_'.join(partes) + '.pdf'

    # Anexar o PDF ao e-mail
    email.attach(pdf_filename, pdf_content, 'application/pdf')

    # Enviar o e-mail
    email.send()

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
    """Converte Django User IDs selecionados no modal para EquipeProjeto.

    UI G1-T5 trabalha com User via MembroEquipe, mas o modelo persistente
    existente armazena EquipeProjeto em AtividadeRegistro.equipe_adicional.
    IDs de usuários fora do projeto são ignorados pela filtragem projeto+equipe.
    """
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

    Cria instâncias de AtividadeRegistroFoto e AtividadeRegistroListaPresenca
    a partir dos arquivos enviados em ``request.FILES``. É seguro chamar
    mesmo quando não há arquivos — itera sobre listas vazias e não faz nada.

    Se ``PIL.UnidentifiedImageError`` for levantado por um arquivo inválido
    no campo ``fotos`` (ex.: um .txt enviado como imagem), o erro é logado
    e o arquivo é pulado — a transação não é abortada. Isso preserva o
    contrato de "salvar qualquer dado" no fluxo de rascunho.

    Args:
        registro: Instância de AtividadeRegistro já persistida (tem pk).
        files: ``request.FILES`` ou qualquer objeto com ``.getlist()``.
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
    # Campos simples (str/int) — atribui diretamente do POST
    field_map = {
        'projeto': 'projeto_id',
        'componente': 'componente_id',
        'atividade': 'atividade_id',
        'subatividade': 'subatividade_id',
        'equipe_projeto': 'equipe_projeto_id',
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
    }
    data = form.data
    date_fields = {'data_inicio', 'data_final'}
    for form_field, attr in field_map.items():
        value = data.get(form_field, '')
        if value:
            if form_field in date_fields:
                from datetime import date
                try:
                    value = date.fromisoformat(value)
                except (ValueError, TypeError):
                    continue
            setattr(instance, attr, value)
    return instance


def _build_bound_state(form, erros_indicadores=None):
    if not form.is_bound:
        return {}
    indicadores = {}
    for key in form.data:
        if key.startswith('indicadores_'):
            values = form.data.getlist(key)
            indicadores[key] = values[0] if len(values) == 1 else values

    projeto_id = form.data.get('projeto', '')
    componente_id = form.data.get('componente', '')
    atividade_id = form.data.get('atividade', '')

    from ..models import Subatividade

    projeto_options = form.fields['projeto'].queryset
    componente_options = (
        Componente.objects.filter(projeto_id=projeto_id).order_by('codigo')
        if projeto_id and str(projeto_id).isdigit() else Componente.objects.none()
    )
    atividade_options = (
        Atividade.objects.filter(componente_id=componente_id).order_by('codigo')
        if componente_id and str(componente_id).isdigit() else Atividade.objects.none()
    )
    subatividade_options = (
        Subatividade.objects.filter(atividade_id=atividade_id).order_by('id')
        if atividade_id and str(atividade_id).isdigit() else Subatividade.objects.none()
    )
    equipe_projeto_options = (
        EquipeProjeto.objects.filter(projeto_id=projeto_id)
        if projeto_id and str(projeto_id).isdigit() else EquipeProjeto.objects.none()
    )

    return {
        'projeto': projeto_id,
        'componente': componente_id,
        'atividade': atividade_id,
        'subatividade': form.data.get('subatividade', ''),
        'equipe_projeto': form.data.get('equipe_projeto', ''),
        'equipe_adicional': form.data.getlist('equipe_adicional'),
        'indicadores': indicadores,
        'step': _first_error_step(form, erros_indicadores),
        'projeto_options': projeto_options,
        'componente_options': componente_options,
        'atividade_options': atividade_options,
        'subatividade_options': subatividade_options,
        'equipe_projeto_options': equipe_projeto_options,
    }


def _build_bound_state_json(bound_state):
    """Versão JSON-serializável do bound_state (sem QuerySets)."""
    if not bound_state:
        return {}
    return {k: v for k, v in bound_state.items() if not k.endswith('_options')}


def _build_bound_state_from_ids(projeto_id, componente_id, atividade_id, subatividade_id, equipe_projeto_id=None):
    """Helper compartilhado. POST: lê de form.data. GET (edição/criação pós-save): lê do instance.

    Retorna o shape que o template v2 espera: ids, *_options (QuerySets filtrados) e step=1.
    """
    from ..models import Subatividade
    projeto_id = projeto_id or ''
    componente_id = componente_id or ''
    atividade_id = atividade_id or ''
    return {
        'projeto': projeto_id,
        'componente': componente_id,
        'atividade': atividade_id,
        'subatividade': subatividade_id or '',
        'equipe_projeto': equipe_projeto_id or '',
        'equipe_adicional': [],
        'indicadores': {},
        'step': 1,
        'projeto_options': Projeto.objects.all(),
        'componente_options': (
            Componente.objects.filter(projeto_id=projeto_id).order_by('codigo')
            if projeto_id and str(projeto_id).isdigit() else Componente.objects.none()
        ),
        'atividade_options': (
            Atividade.objects.filter(componente_id=componente_id).order_by('codigo')
            if componente_id and str(componente_id).isdigit() else Atividade.objects.none()
        ),
        'subatividade_options': (
            Subatividade.objects.filter(atividade_id=atividade_id).order_by('id')
            if atividade_id and str(atividade_id).isdigit() else Subatividade.objects.none()
        ),
        'equipe_projeto_options': (
            EquipeProjeto.objects.filter(projeto_id=projeto_id)
            if projeto_id and str(projeto_id).isdigit() else EquipeProjeto.objects.none()
        ),
    }


def _build_bound_state_from_form(form):
    """Constrói bound_state a partir de um form bound (POST path)."""
    return _build_bound_state_from_ids(
        form.data.get('projeto'),
        form.data.get('componente'),
        form.data.get('atividade'),
        form.data.get('subatividade'),
        form.data.get('equipe_projeto'),
    )


def _build_bound_state_from_instance(registro):
    """Constrói bound_state a partir de uma instance persistida (GET edit / POST rascunho).

    T4 — A1 v2 (2026-06-10): edição de rascunho precisa reidratar selects
    dependentes. POST de rascunho também precisa (usuário fica no form,
    então selects devem aparecer com valores salvos).
    """
    state = _build_bound_state_from_ids(
        registro.projeto_id,
        registro.componente_id,
        registro.atividade_id,
        registro.subatividade_id,
        registro.equipe_projeto_id,
    )
    # G1-T5: reidratar usuarios_adicionais a partir de equipe_adicional (M2M)
    if registro.pk:
        usuarios_info = []
        User = get_user_model()
        for ep in registro.equipe_adicional.select_related(
            'equipe__instituicao'
        ).all():
            membro = MembroEquipe.objects.filter(
                equipe=ep.equipe
            ).select_related('user', 'equipe__instituicao').first()
            if membro and membro.user:
                user = membro.user
                nome = user.get_full_name() or user.username
                org = ep.equipe.instituicao.sigla or ep.equipe.instituicao.nome
                cargo = ep.equipe.cargo or ''
                label = f'{nome} — {cargo} ({org})' if cargo else f'{nome} ({org})'
                usuarios_info.append({
                    'user_id': user.id,
                    'equipe_projeto_id': ep.id,
                    'label': label,
                })
        state['usuarios_adicionais_info'] = usuarios_info

        indicadores_valores = {}

        def _prefix(obj):
            if obj.indicador_financiador_id:
                return f'indicadores_fin_{obj.indicador_financiador_id}'
            return f'indicadores_{obj.indicador_id}'

        for p in Pessoas.objects.filter(atividade_registro=registro):
            prefix = _prefix(p)
            for field in (
                'total_pessoas', 'homens', 'mulheres', 'jovens',
                'pct_indigenas', 'pct_extrativistas', 'pct_quilombolas',
                'servidor_publico', 'foco',
            ):
                value = getattr(p, field)
                if value not in (None, ''):
                    indicadores_valores[f'{prefix}_{field}'] = value

        for o in Organizacoes.objects.filter(atividade_registro=registro):
            prefix = _prefix(o)
            for field in (
                'total_organizacoes', 'org_sociedade_civil', 'org_indigenas',
                'org_extrativistas', 'org_governo', 'foco',
            ):
                value = getattr(o, field)
                if value not in (None, ''):
                    indicadores_valores[f'{prefix}_{field}'] = value

        for a in Area.objects.filter(atividade_registro=registro):
            prefix = _prefix(a)
            if a.ha_restrito is not None:
                indicadores_valores[f'{prefix}_ha_restrito'] = a.ha_restrito
            tis = list(a.tis.values_list('id', flat=True))
            ucs = list(a.ucs.values_list('id', flat=True))
            pas = list(a.pas.values_list('id', flat=True))
            tucs = list(a.tucs.values_list('id', flat=True))
            if tis:
                indicadores_valores[f'{prefix}_tis'] = tis
            if ucs:
                indicadores_valores[f'{prefix}_ucs'] = ucs
            if pas:
                indicadores_valores[f'{prefix}_pas'] = pas
            if tucs:
                indicadores_valores[f'{prefix}_tucs'] = tucs

        for f in Fundo.objects.filter(atividade_registro=registro):
            prefix = _prefix(f)
            for field in ('quantidade', 'valor_total', 'tipo'):
                value = getattr(f, field)
                if value not in (None, ''):
                    indicadores_valores[f'{prefix}_{field}'] = value

        for pl in Planos.objects.filter(atividade_registro=registro):
            prefix = _prefix(pl)
            if pl.plano_id:
                indicadores_valores[f'{prefix}_plano_id'] = pl.plano_id
            if pl.situacao_nova:
                indicadores_valores[f'{prefix}_situacao_nova'] = pl.situacao_nova

        state['indicadores_valores'] = indicadores_valores
    return state


