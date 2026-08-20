"""AL/DOE - Diário Oficial do Estado de Alagoas.

Portal: https://diario.imprensaoficial.al.gov.br/  (SPA)
Método: requests (API REST própria).

O SPA consome /apinova/api/editions/published?page=1, que retorna
{"editions": [{"publication_date": "AAAA-MM-DDThh:mm:ssZ", ...}]}.
A primeira página traz as edições mais recentes; comparamos a parte de
data de `publication_date` com a data pesquisada.
"""
from __future__ import annotations

import datetime as dt

from ..base import BaseSpider, CheckResult
from ..registry import register

API = "https://diario.imprensaoficial.al.gov.br/apinova/api/editions/published?page=1"


@register("AL/DOE")
class AlDoeSpider(BaseSpider):
    def check(self, date: dt.date) -> CheckResult:
        resp = self.get(API, headers={
            "Accept": "application/json",
            "Referer": "https://diario.imprensaoficial.al.gov.br/",
        }, verify=False)
        editions = resp.json().get("editions", [])

        alvo = date.strftime("%Y-%m-%d")
        for ed in editions:
            pub = str(ed.get("publication_date", ""))[:10]
            if pub == alvo:
                return CheckResult.sim(f"edição nº {ed.get('number')}")
        return CheckResult.nao("sem edição para a data na 1ª página")
