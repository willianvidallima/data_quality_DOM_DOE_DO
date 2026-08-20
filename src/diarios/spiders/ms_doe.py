"""MS/DOE - Diário Oficial do Estado do Mato Grosso do Sul.

Portal: https://www.diariooficial.ms.gov.br/
Método: requests + bs4 (a home é renderizada no servidor).

A home lista as edições recentes; a data de cada edição fica num
`div.texto` com o texto "Data : DD/MM/AAAA". Se alguma dessas datas
bater com a data pesquisada, há diário. (Há outras datas na página —
datepicker, eventos — por isso restringimos a `div.texto`.)
"""
from __future__ import annotations

import datetime as dt
import re

from bs4 import BeautifulSoup

from ..base import BaseSpider, CheckResult
from ..registry import register

HOME = "https://www.diariooficial.ms.gov.br/"
DATE_RE = re.compile(r"\d{2}/\d{2}/\d{4}")


@register("MS/DOE")
class MsDoeSpider(BaseSpider):
    def check(self, date: dt.date) -> CheckResult:
        resp = self.get(HOME, verify=False)
        resp.encoding = resp.apparent_encoding or "utf-8"
        soup = BeautifulSoup(resp.text, "lxml")

        alvo = date.strftime("%d/%m/%Y")
        datas = set()
        for el in soup.select("div.texto"):
            m = DATE_RE.search(el.get_text())
            if m:
                datas.add(m.group(0))
        if alvo in datas:
            return CheckResult.sim(f"edição de {alvo}")
        return CheckResult.nao("sem edição para a data na lista de recentes")
