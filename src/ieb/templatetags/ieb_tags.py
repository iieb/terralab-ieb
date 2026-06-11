"""Template tags para IEB — exibição de identidade do usuário."""
from django import template

from ieb.utils.identidade import display_usuario_com_organizacao

register = template.Library()


@register.filter(name='display_com_org')
def display_com_org(user):
    """Exibe usuário como 'Nome (Organização)'.

    Uso no template: {{ user|display_com_org }}
    """
    return display_usuario_com_organizacao(user)
