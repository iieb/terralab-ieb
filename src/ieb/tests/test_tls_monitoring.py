"""Testes da classificação de expiração TLS (scripts/check_tls_expiry.py) — Issue #58."""
import importlib.util
import sys
from pathlib import Path

from django.test import SimpleTestCase

_SCRIPT_PATH = Path(__file__).resolve().parents[3] / "scripts" / "check_tls_expiry.py"
_spec = importlib.util.spec_from_file_location("check_tls_expiry", _SCRIPT_PATH)
check_tls_expiry = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("check_tls_expiry", check_tls_expiry)
_spec.loader.exec_module(check_tls_expiry)

classificar = check_tls_expiry.classificar


class ClassificarTest(SimpleTestCase):
    """classificar() é pura (sem rede) — testa só a lógica de limiares."""

    def test_45_dias_ok(self):
        self.assertEqual(classificar(45, [30, 14, 7]), ("OK", 0))

    def test_30_dias_alerta_30(self):
        self.assertEqual(classificar(30, [30, 14, 7]), ("ALERTA_30", 10))

    def test_15_dias_ainda_alerta_30(self):
        self.assertEqual(classificar(15, [30, 14, 7]), ("ALERTA_30", 10))

    def test_14_dias_alerta_14(self):
        self.assertEqual(classificar(14, [30, 14, 7]), ("ALERTA_14", 14))

    def test_7_dias_critico_7(self):
        self.assertEqual(classificar(7, [30, 14, 7]), ("CRITICO_7", 20))

    def test_3_dias_critico_7(self):
        self.assertEqual(classificar(3, [30, 14, 7]), ("CRITICO_7", 20))

    def test_vencido(self):
        self.assertEqual(classificar(-1, [30, 14, 7]), ("VENCIDO", 30))

    def test_limiares_customizados(self):
        self.assertEqual(classificar(12, [20, 10, 5]), ("ALERTA_20", 10))

    def test_erro_de_leitura(self):
        self.assertEqual(classificar(None, [30, 14, 7]), ("ERRO", 30))
