"""MT/DOE - Diário Oficial do Estado de Mato Grosso (IOMAT).

Portal: https://www.iomat.mt.gov.br/  ·  Plataforma EGBA  ·  requests.
Ver `_egba.py`.
"""
from ..registry import register
from ._egba import EgbaRequestsSpider


@register("MT/DOE")
class MtDoeSpider(EgbaRequestsSpider):
    base_url = "https://www.iomat.mt.gov.br"
