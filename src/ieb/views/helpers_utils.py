"""Utilidades genéricas: normalização de strings e geração de PDF."""

import unicodedata
import re
from io import BytesIO

from django.template.loader import render_to_string
from xhtml2pdf import pisa


def normalize_string(s):
    """Remove acentos e caracteres especiais, converte para snake_case lower."""
    s = unicodedata.normalize('NFD', s)
    s = s.encode('ascii', 'ignore').decode('utf-8')
    s = re.sub(r'\s+', '_', s.lower())
    return s


def gerar_pdf(template_src, context_dict):
    """Gera um PDF a partir de um template HTML renderizado."""
    context_dict.update({'request': None})

    template_str = render_to_string(template_src, context_dict)
    result = BytesIO()

    pdf = pisa.CreatePDF(BytesIO(template_str.encode("utf-8")), dest=result)

    if not pdf.err:
        return result.getvalue()
    return None
