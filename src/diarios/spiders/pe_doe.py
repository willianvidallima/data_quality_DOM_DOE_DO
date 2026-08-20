"""PE/DOE - Diário Oficial do Estado de Pernambuco (CEPE).

Portal: https://diariooficial.cepe.com.br/diariooficialweb/  ·  plataforma sdoe/cepe.
Método: requests (backend `existeDiario`). Ver `_sdoe.py`.
"""
from ..registry import register
from ._sdoe import SdoeSpider


@register("PE/DOE")
class PeDoeSpider(SdoeSpider):
    base_url = "https://diariooficial.cepe.com.br"
    codigo = "1"
