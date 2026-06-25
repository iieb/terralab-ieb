"""Testes extraídos de tests.py — Issue #6."""

from django.test import TestCase

class BuildIndicadoresConfigTest(TestCase):
    """DI-0: garante que _build_indicadores_config() tem 'planos' (e não causa double-render).

    O JS `renderIndicador()` em v2/indicadores.js (~L78-82) faz
        const config = indicadoresConfig[item.tipo];
        if (!config) { console.warn(...); return; }
    Se a config não tiver a chave 'planos', indicadores Danida tipo 'planos'
    (PL01-PL03) são silenciosamente ignorados em criação v2, pós-rascunho v2 e
    edição v2 (todos usam a função _build_indicadores_config()).
    """

    def test_planos_esta_na_config(self):
        """A chave 'planos' deve existir (contém PESSOAS_CONFIG)."""
        from ieb.views import _build_indicadores_config
        cfg = _build_indicadores_config()
        self.assertIn('planos', cfg)
        self.assertIsInstance(cfg['planos'], list)
        # D16: planos agora tem PESSOAS_CONFIG mergeado
        self.assertGreater(len(cfg['planos']), 0)

    def test_planos_config_nao_duplica_situacao_nova(self):
        """Anti-double-render: config de 'planos' NÃO pode ter situacao_nova/plano_id.

        Esses campos são responsabilidade do bloco hardcoded em
        v2/indicadores.js (~L113-150, renderIndicador). Se o config também
        os definir, o JS renderiza os mesmos campos duas vezes (uma do
        hardcoded, outra do config).
        """
        from ieb.views import _build_indicadores_config
        cfg = _build_indicadores_config()['planos']
        field_names = [f.get('name') for f in cfg if f.get('name')]
        self.assertNotIn('situacao_nova', field_names)
        self.assertNotIn('plano_id', field_names)

    def test_planos_config_e_lista_nao_dict(self):
        """O valor de 'planos' deve ser lista (não dict, não None)."""
        from ieb.views import _build_indicadores_config
        cfg = _build_indicadores_config()['planos']
        self.assertIsInstance(cfg, list)
