"""DF/DO - Diário Oficial do Distrito Federal (DODF).

Portal: https://www.dodf.df.gov.br/dodf/jornal/diario
Método: requests (POST no endpoint `indicador`).

A página monta o calendário chamando POST /dodf/jornal/indicador com
`mes` (0-indexed: janeiro=0 ... julho=6) e `ano`. A resposta traz
`data` = {"AAAAMMDD": ["integra", "extra", ...]} para os dias com edição.
Se a data pesquisada for uma chave com lista não vazia, há diário.
"""
from __future__ import annotations

import datetime as dt

from ..base import BaseSpider, CheckResult
from ..registry import register

API = "https://www.dodf.df.gov.br/dodf/jornal/indicador"


@register("DF/DO")
class DfDoSpider(BaseSpider):
    def check(self, date: dt.date) -> CheckResult:
        resp = self.session.post(API, headers={
            "Accept": "application/json",
            "X-Requested-With": "XMLHttpRequest",
            "Referer": "https://www.dodf.df.gov.br/dodf/jornal/diario",
        }, data={"mes": date.month - 1, "ano": date.year}, timeout=30, verify=False)
        data = resp.json().get("data", {})

        tipos = data.get(date.strftime("%Y%m%d"))
        if tipos:
            return CheckResult.sim(", ".join(tipos))
        return CheckResult.nao("sem edição para a data no calendário do mês")
