"""Hub de compatibilidade — re-exporta todos os nomes dos submódulos.

Todos os imports `from .helpers import X` continuam funcionando.
"""
from .helpers_utils import (  # noqa: F401
    normalize_string,
    gerar_pdf,
)
from .helpers_notificacao import (  # noqa: F401
    enviar_email_notificacao,
)
from .helpers_form_utils import (  # noqa: F401
    _derivar_equipe_projeto_do_usuario,
    FIELD_STEP,
    _first_error_step,
    _equipes_projeto_from_usuarios_adicionais,
    _aplicar_usuarios_adicionais,
    _salvar_anexos_atividade,
    _build_instance_from_form_data,
)
from .helpers_bound_state import (  # noqa: F401
    _build_bound_state,
    _build_bound_state_json,
    _build_bound_state_from_ids,
    _build_bound_state_from_form,
    _build_bound_state_from_instance,
)

# Compat: repr de __all__ para quem usar `from .helpers import *`
__all__ = [
    'normalize_string',
    'gerar_pdf',
    'enviar_email_notificacao',
    '_derivar_equipe_projeto_do_usuario',
    'FIELD_STEP',
    '_first_error_step',
    '_equipes_projeto_from_usuarios_adicionais',
    '_aplicar_usuarios_adicionais',
    '_salvar_anexos_atividade',
    '_build_instance_from_form_data',
    '_build_bound_state',
    '_build_bound_state_json',
    '_build_bound_state_from_ids',
    '_build_bound_state_from_form',
    '_build_bound_state_from_instance',
]
