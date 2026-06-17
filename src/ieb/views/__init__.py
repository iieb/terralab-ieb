# Re-export all public names from atividade.py and helpers.py
# This allows `from ieb.views import X` to keep working after the refactor.
from .atividade import *  # noqa: F401, F403
from .helpers import *  # noqa: F401, F403
from .dashboard import *  # noqa: F401, F403
from .atividade import (
    # logger already re-exported by * above (no leading underscore),
    # but listed explicitly so it remains visible even if __all__
    # is added to atividade.py later.
    logger,  # noqa: F401
    _build_indicadores_config,  # noqa: F401 — starts with _, not caught by *
    _salvar_indicadores,  # noqa: F401
)
from .helpers import (
    _derivar_equipe_projeto_do_usuario,  # noqa: F401 — starts with _, not caught by *
    _first_error_step,  # noqa: F401
    _equipes_projeto_from_usuarios_adicionais,  # noqa: F401
    _aplicar_usuarios_adicionais,  # noqa: F401
    _salvar_anexos_atividade,  # noqa: F401
    _build_instance_from_form_data,  # noqa: F401
    _build_bound_state,  # noqa: F401
    _build_bound_state_json,  # noqa: F401
    _build_bound_state_from_ids,  # noqa: F401
    _build_bound_state_from_form,  # noqa: F401
    _build_bound_state_from_instance,  # noqa: F401
)
from .dashboard import (
    _danida_projects_queryset,  # noqa: F401 — starts with _, not caught by *
    _classificar_percentual_meta,  # noqa: F401
    _prioridade_status_meta,  # noqa: F401
    _build_pie_chart,  # noqa: F401
)
from .entidades import *  # noqa: F401, F403
