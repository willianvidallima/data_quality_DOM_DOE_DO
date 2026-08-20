"""TO/DOE - Diário Oficial do Estado do Tocantins.

Portal: https://diariooficial.to.gov.br/
Método: requests + bs4 (home renderizada no servidor).

A home traz a última edição em `.edicaodoe` e uma lista de edições
recentes com links para `doe.to.gov.br/diario/<id>/download`, cujo texto
contém "de DD/MM/AAAA". Coletamos as datas desses elementos e verificamos
se a data pesquisada está presente.
"""
from __future__ import annotations

import datetime as dt
import re

from bs4 import BeautifulSoup

from ..base import BaseSpider, CheckResult
from ..registry import register

HOME = "https://diariooficial.to.gov.br/"
DATE_RE = re.compile(r"\d{2}/\d{2}/\d{4}")


@register("TO/DOE")
class ToDoeSpider(BaseSpider):
    def check(self, date: dt.date) -> CheckResult:
        resp = self.get(HOME, verify=False)
        resp.encoding = resp.apparent_encoding or "utf-8"
        soup = BeautifulSoup(resp.text, "lxml")

        alvo = date.strftime("%d/%m/%Y")
        datas = set()
        for el in soup.select(".edicaodoe"):
            datas.update(DATE_RE.findall(el.get_text(" ", strip=True)))
        for a in soup.find_all("a", href=True):
            if "doe.to.gov.br/diario/" in a["href"]:
                datas.update(DATE_RE.findall(a.get_text(" ", strip=True)))
        if alvo in datas:
            return CheckResult.sim(f"edição de {alvo}")
        return CheckResult.nao("sem edição para a data na lista de recentes")
