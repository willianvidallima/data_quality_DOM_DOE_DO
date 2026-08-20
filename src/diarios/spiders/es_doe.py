"""ES/DOE - Diário Oficial do Estado do Espírito Santo (IOES/DIO).

Portal: https://ioes.dio.es.gov.br/  ·  Plataforma EGBA  ·  requests.
Ver `_egba.py`.
"""
from ..registry import register
from ._egba import EgbaRequestsSpider


@register("ES/DOE")
class EsDoeSpider(EgbaRequestsSpider):
    base_url = "https://ioes.dio.es.gov.br"
