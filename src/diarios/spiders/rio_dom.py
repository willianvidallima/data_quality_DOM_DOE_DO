"""Rio de Janeiro-RJ/DOM - Diário Oficial do Município do Rio de Janeiro.

Portal: https://doweb.rio.rj.gov.br/  ·  Plataforma EGBA  ·  requests.
Ver `_egba.py`.
"""
from ..registry import register
from ._egba import EgbaRequestsSpider


@register("Rio de Janeiro-RJ/DOM")
class RioDomSpider(EgbaRequestsSpider):
    base_url = "https://doweb.rio.rj.gov.br"
