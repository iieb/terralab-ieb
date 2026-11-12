"""Hub de compatibilidade — re-exporta todos os nomes dos submódulos.

Preserva imports como `from ieb.views.atividade import X`.
A função _processar_indicadores agora vive em atividade_indicadores.py.
"""
from .helpers import *  # noqa: F401, F403, F405
from .ajax import *  # noqa: F401, F403, F405
from .dashboard import *  # noqa: F401, F403, F405
from .entidades import *  # noqa: F401, F403, F405
from .atividade_config import *  # noqa: F401, F403, F405
from .atividade_indicadores import *  # noqa: F401, F403, F405
from .atividade_detalhe import *  # noqa: F401, F403, F405
from .atividade_edicao import *  # noqa: F401, F403, F405
from .atividade_form import *  # noqa: F401, F403, F405
from .atividade_status import *  # noqa: F401, F403, F405

import logging
logger = logging.getLogger(__name__)

# Underscore-prefixed names: * imports don't catch these
from .atividade_indicadores import (  # noqa: F401
    _processar_indicadores,
    _salvar_indicadores,
    _build_erros_fields_pessoas,
    _criar_pessoas,
    _new_indicadores_maps,
    _parse_int,
    _parse_float,
    _create_m2m_result,
)
from .atividade_config import (  # noqa: F401
    _build_indicadores_config,
    _build_indicadores_config_legado,
)
from .helpers import (  # noqa: F401
    _aplicar_usuarios_adicionais,
    _build_bound_state,
    _build_bound_state_from_instance,
    _build_bound_state_json,
    _build_instance_from_form_data,
    _derivar_equipe_projeto_do_usuario,
    _salvar_anexos_atividade,
)
