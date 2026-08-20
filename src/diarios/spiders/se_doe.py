"""SE/DOE - Diário Oficial do Estado de Sergipe (IOSE).

Portal: https://iose.se.gov.br/  ·  Plataforma EGBA  ·  requests.
Ver `_egba.py`.
"""
from ..registry import register
from ._egba import EgbaRequestsSpider


@register("SE/DOE")
class SeDoeSpider(EgbaRequestsSpider):
    base_url = "https://iose.se.gov.br"
