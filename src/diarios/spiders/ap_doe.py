"""AP/DOE - Diário Oficial do Estado do Amapá (DIOFE).

Portal: https://diofe.portal.ap.gov.br/  ·  Plataforma EGBA  ·  requests.
Ver `_egba.py`.
"""
from ..registry import register
from ._egba import EgbaRequestsSpider


@register("AP/DOE")
class ApDoeSpider(EgbaRequestsSpider):
    base_url = "https://diofe.portal.ap.gov.br"
