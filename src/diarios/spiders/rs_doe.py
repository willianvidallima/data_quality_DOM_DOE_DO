"""RS/DOE - Diário Oficial do Estado do Rio Grande do Sul.

Portal: https://www.diariooficial.rs.gov.br/  (SPA Angular)
Método: requests (backend REST próprio).

O SPA consome o backend:
    https://doe-backend.pro.rs.gov.br/public/diarios/lista?tipoDiario=0
que devolve uma lista das edições recentes, cada uma com `dataString`
no formato AAAA-MM-DD. tipoDiario=0 = DOE. Se alguma edição tiver
`dataString` igual à data pesquisada, há diário.

A lista traz apenas as edições mais recentes; como só verificamos hoje e
ontem, elas sempre estarão no topo da lista.
"""
from __future__ import annotations

import datetime as dt

from ..base import BaseSpider, CheckResult
from ..registry import register

API = "https://doe-backend.pro.rs.gov.br/public/diarios/lista?tipoDiario=0"


@register("RS/DOE")
class RsDoeSpider(BaseSpider):
    def check(self, date: dt.date) -> CheckResult:
        resp = self.get(API, headers={
            "Accept": "application/json",
            "Origin": "https://www.diariooficial.rs.gov.br",
            "Referer": "https://www.diariooficial.rs.gov.br/",
        }, verify=False)
        itens = resp.json()
        alvo = date.strftime("%Y-%m-%d")
        for it in itens:
            if str(it.get("dataString", "")).strip() == alvo:
                return CheckResult.sim(f"edição nº {it.get('numeroEdicao')}")
        return CheckResult.nao("sem edição para a data")
