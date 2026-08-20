"""SC/DOE - Diário Oficial do Estado de Santa Catarina.

Portal: https://portal.doe.sea.sc.gov.br/  (SPA)
Método: requests (API REST própria).

O SPA consome /apis/jornal/ com filtro de período (dtStart/dtEnd). A
resposta traz records.data[] com `dtPublicacao` (ISO). Consultamos o
intervalo da própria data pesquisada e verificamos se há edição publicada
nela.
"""
from __future__ import annotations

import datetime as dt

from ..base import BaseSpider, CheckResult
from ..registry import register

API = ("https://portal.doe.sea.sc.gov.br/apis/jornal/"
       "?page=1&perPage=50&dtStart={d}%2000:00:00&dtEnd={d}%2023:59:59")


@register("SC/DOE")
class ScDoeSpider(BaseSpider):
    def check(self, date: dt.date) -> CheckResult:
        d = date.strftime("%Y-%m-%d")
        resp = self.get(API.format(d=d), headers={
            "Accept": "application/json",
            "Referer": "https://portal.doe.sea.sc.gov.br/",
        }, verify=False)
        data = resp.json().get("records", {}).get("data", [])

        for rec in data:
            if str(rec.get("dtPublicacao", ""))[:10] == d:
                return CheckResult.sim(f"edição nº {rec.get('vlNumero')}")
        if data:
            return CheckResult.sim(f"{len(data)} edição(ões) no período")
        return CheckResult.nao("sem edição para a data")
