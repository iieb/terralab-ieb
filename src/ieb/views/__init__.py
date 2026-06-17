# Re-export all public names from atividade.py
# This allows `from ieb.views import X` to keep working after the refactor.
from .atividade import *  # noqa: F401, F403
from .atividade import (
    # logger already re-exported by * above (no leading underscore),
    # but listed explicitly so it remains visible even if __all__
    # is added to atividade.py later.
    logger,  # noqa: F401
    _build_indicadores_config,  # noqa: F401 — starts with _, not caught by *
    _salvar_indicadores,  # noqa: F401
    _build_bound_state_from_instance,  # noqa: F401
)
