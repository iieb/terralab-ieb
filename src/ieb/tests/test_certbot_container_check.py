"""Testes de scripts/check_certbot_container.sh com stub de `docker` no PATH.

Cobre a classificação do healthcheck do container certbot: container sem
healthcheck precisa falhar (falha aberta), não passar como ok.
"""
import os
import subprocess
import tempfile
from pathlib import Path

from django.test import SimpleTestCase

_SCRIPT_PATH = Path(__file__).resolve().parents[3] / "scripts" / "check_certbot_container.sh"

_STUB_DOCKER = """#!/bin/sh
case "$1" in
  inspect)
    case "$3" in
      *State.Status*) printf '%s\\n' "${STUB_STATUS:-running}" ;;
      *State.Restarting*) printf '%s\\n' "${STUB_RESTARTING:-false}" ;;
      *State.Health.Status*)
        if [ "${STUB_HEALTH_FAIL:-0}" = "1" ]; then
          exit 1
        fi
        printf '%s\\n' "${STUB_HEALTH-<no value>}"
        ;;
      *) exit 1 ;;
    esac
    ;;
  exec)
    exit 0
    ;;
  *)
    exit 1
    ;;
esac
"""


class CertbotContainerCheckTest(SimpleTestCase):
    def _run(self, **env_overrides):
        with tempfile.TemporaryDirectory() as tmpdir:
            docker_stub = Path(tmpdir) / "docker"
            docker_stub.write_text(_STUB_DOCKER)
            docker_stub.chmod(0o755)
            (Path(tmpdir) / ".env").write_text("DOMAIN=example.test\n")

            env = {
                **os.environ,
                "PATH": f"{tmpdir}:{os.environ['PATH']}",
            }
            env.update(env_overrides)
            return subprocess.run(
                ["/bin/sh", str(_SCRIPT_PATH)],
                cwd=tmpdir,
                env=env,
                capture_output=True,
                text=True,
            )

    def test_healthy_passa(self):
        result = self._run(STUB_HEALTH="healthy")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("componente=healthcheck detalhe=healthy", result.stdout)

    def test_starting_passa(self):
        result = self._run(STUB_HEALTH="starting")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_unhealthy_falha(self):
        result = self._run(STUB_HEALTH="unhealthy")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("check=fail componente=healthcheck", result.stdout)

    def test_sem_healthcheck_falha(self):
        result = self._run(STUB_HEALTH="<no value>")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "check=fail componente=healthcheck detalhe=sem_healthcheck",
            result.stdout,
        )

    def test_health_vazio_falha(self):
        result = self._run(STUB_HEALTH="")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn(
            "check=fail componente=healthcheck detalhe=sem_healthcheck",
            result.stdout,
        )

    def test_inspect_com_erro_falha(self):
        result = self._run(STUB_HEALTH_FAIL="1")
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn("check=ok componente=status detalhe=running", result.stdout)
        self.assertIn("check=ok componente=restarting detalhe=false", result.stdout)
        self.assertIn("check=fail componente=healthcheck", result.stdout)
