"""Macaé-RJ/DOM - Diário Oficial do Município de Macaé.

Portal: https://do.macae.rj.gov.br/
Método: requests (endpoint DataTables `index/listarajax`).

`index/listarajax` devolve um JSON DataTables com todos os registros, cada
um com o campo `publicacao` iniciando por "DD/MM/AAAA". Coletamos essas
datas e verificamos a data pesquisada.
"""
from __future__ import annotations

import datetime as dt
import re

from ..base import BaseSpider, CheckResult
from ..registry import register

API = "https://do.macae.rj.gov.br/index/listarajax"
DATE_RE = re.compile(r"(\d{2}/\d{2}/\d{4})")


@register("Macae-RJ/DOM")
class MacaeDomSpider(BaseSpider):
    def check(self, date: dt.date) -> CheckResult:
        resp = self.get(API, headers={
            "Accept": "*/*",
            "X-Requested-With": "XMLHttpRequest",
            "Referer": "https://do.macae.rj.gov.br/",
        }, verify=False)
        data = resp.json().get("data", [])

        alvo = date.strftime("%d/%m/%Y")
        datas = set()
        for rec in data:
            m = DATE_RE.match(str(rec.get("publicacao", "")).strip())
            if m:
                datas.add(m.group(1))
        if alvo in datas:
            return CheckResult.sim(f"edição de {alvo}")
        return CheckResult.nao("sem edição para a data")
