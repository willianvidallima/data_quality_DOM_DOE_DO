"""RR/DOE - Diário Oficial do Estado de Roraima.

Portal: https://www.imprensaoficial.rr.gov.br/  ->  /app/_inicial/
Método: requests + regex.

A página `_inicial` lista "Últimas publicações do mês MM/AAAA"; cada
edição tem um input oculto `doe` com o caminho do PDF no formato
"AAAA/MM/doe-AAAAMMDD.pdf". Extraímos essas datas e verificamos a data
pesquisada. (A lista cobre o mês corrente — suficiente para hoje/ontem.)
"""
from __future__ import annotations

import datetime as dt
import re

from ..base import BaseSpider, CheckResult
from ..registry import register

HOME = "https://www.imprensaoficial.rr.gov.br/app/_inicial/"
DOE_RE = re.compile(r"doe-(\d{4})(\d{2})(\d{2})\.pdf")


@register("RR/DOE")
class RrDoeSpider(BaseSpider):
    def check(self, date: dt.date) -> CheckResult:
        resp = self.get(HOME, headers={
            "Referer": "https://www.imprensaoficial.rr.gov.br/",
        }, verify=False)
        resp.encoding = resp.apparent_encoding or "utf-8"

        datas = {f"{y}-{m}-{d}" for y, m, d in DOE_RE.findall(resp.text)}
        alvo = date.strftime("%Y-%m-%d")
        if alvo in datas:
            return CheckResult.sim(f"edição de {date:%d/%m/%Y}")
        return CheckResult.nao("sem edição para a data (últimas publicações do mês)")
