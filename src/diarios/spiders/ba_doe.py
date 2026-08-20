"""BA/DOE - Diário Oficial do Estado da Bahia (DOOL/EGBA).

Portal: https://dool.egba.ba.gov.br/  ·  Plataforma EGBA  ·  requests.
Ver `_egba.py`.
"""
from ..registry import register
from ._egba import EgbaRequestsSpider


@register("BA/DOE")
class BaDoeSpider(EgbaRequestsSpider):
    base_url = "https://dool.egba.ba.gov.br"
