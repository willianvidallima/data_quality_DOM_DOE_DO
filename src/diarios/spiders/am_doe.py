"""AM/DOE - Diário Oficial do Estado do Amazonas.

Portal: https://diario.imprensaoficial.am.gov.br/  ·  Plataforma EGBA  ·  requests.
Ver `_egba.py`.
"""
from ..registry import register
from ._egba import EgbaRequestsSpider


@register("AM/DOE")
class AmDoeSpider(EgbaRequestsSpider):
    base_url = "https://diario.imprensaoficial.am.gov.br"
