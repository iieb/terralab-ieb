"""Helpers e constantes compartilhadas entre os testes do app ieb.

Extraído de tests.py durante a refatoração da Issue #6.
"""
import json
import tempfile
from html.parser import HTMLParser
from pathlib import Path

from django.contrib.auth import get_user_model


ATIVIDADES_TEST_DATA = [
    {
        'cod_componente': '1',
        'componente': 'Componente de teste',
        'atividades': [
            {
                'cod_atividade': '1.1',
                'atividade': 'Atividade de teste',
                'subatividades': [
                    {
                        'cod_subatividade': '1.1.1',
                        'descricao': 'Subatividade de teste',
                    }
                ],
            }
        ],
    }
]

_TEMP_JSON_FILES = []


def _vincular_usuario_equipe(user, projeto=None):
    """D2 G1 helper: garante que o user tem MembroEquipe + EquipeProjeto.

    Se projeto=None, usa o primeiro projeto do setup_dados_dev_danida.
    Cria instituição, equipe, membro e equipe_projeto se não existirem.
    """
    from ieb.models import Instituicao, Equipe, MembroEquipe, EquipeProjeto, Projeto
    if MembroEquipe.objects.filter(user=user).exists():
        return
    inst, _ = Instituicao.objects.get_or_create(
        sigla=f'TST-{user.username[:8]}',
        defaults={'nome': f'Teste {user.username}'},
    )
    equipe, _ = Equipe.objects.get_or_create(
        nome=f'Equipe {user.username[:8]}',
        defaults={
            'cargo': 'Teste',
            'cpf': f'{user.pk:011d}'[:11],
            'instituicao': inst,
        },
    )
    MembroEquipe.objects.create(user=user, equipe=equipe)
    if projeto is None:
        projeto = Projeto.objects.first()
    if projeto:
        EquipeProjeto.objects.get_or_create(equipe=equipe, projeto=projeto)


def _atividades_json_temporario():
    arquivo = tempfile.NamedTemporaryFile(
        mode='w', suffix='.json', encoding='utf-8', delete=False
    )
    with arquivo:
        json.dump(ATIVIDADES_TEST_DATA, arquivo)
    path = Path(arquivo.name)
    _TEMP_JSON_FILES.append(path)
    return path


def _metas_json_temporario():
    """Cria um metas_export.json temporário com 1 meta para testes do setup_dev."""
    metas_data = [
        {
            "projeto_nome_fant": "Dinamarca",
            "componente_codigo": "1",
            "atividade_codigo": "1.1",
            "indicador_codigo": "DANIDA-P01",
            "base": 0.0,
            "meta": 10.0,
            "data": "2028-12-31",
            "data_inicio": "2026-01-01",
        }
    ]
    arquivo = tempfile.NamedTemporaryFile(
        mode='w', suffix='.json', encoding='utf-8', delete=False
    )
    with arquivo:
        json.dump(metas_data, arquivo)
    path = Path(arquivo.name)
    _TEMP_JSON_FILES.append(path)
    return path


class _JsonScriptParser(HTMLParser):
    def __init__(self, element_id):
        super().__init__()
        self.element_id = element_id
        self.capture = False
        self.data = ''

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == 'script' and attrs.get('id') == self.element_id:
            self.capture = True

    def handle_endtag(self, tag):
        if tag == 'script' and self.capture:
            self.capture = False

    def handle_data(self, data):
        if self.capture:
            self.data += data


def _json_script(response, element_id):
    parser = _JsonScriptParser(element_id)
    parser.feed(response.content.decode())
    return json.loads(parser.data or '{}')


def cleanup_temp_json_files():
    """Remove arquivos JSON temporários criados pelos helpers.

    Idempotente: limpa a lista após remover.
    """
    for path in _TEMP_JSON_FILES:
        path.unlink(missing_ok=True)
    _TEMP_JSON_FILES.clear()
