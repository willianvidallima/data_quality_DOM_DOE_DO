"""MA/DOE - Diário Oficial do Estado do Maranhão.

Portal: https://diariooficial.ma.gov.br/
Método: requests + bs4 (home renderizada no servidor).

A home lista as edições mais recentes (por caderno) em parágrafos com o
texto "... Vol. X, No. Y, AAAA DD/MM/AAAA BAIXAR". Coletamos as datas dos
blocos que contêm "Vol." ou "BAIXAR" e verificamos se a data pesquisada
está entre elas.
"""
from __future__ import annotations

import datetime as dt
import re

from bs4 import BeautifulSoup

from ..base import BaseSpider, CheckResult
from ..registry import register

HOME = "https://diariooficial.ma.gov.br/"
DATE_RE = re.compile(r"\d{2}/\d{2}/\d{4}")


@register("MA/DOE")
class MaDoeSpider(BaseSpider):
    def check(self, date: dt.date) -> CheckResult:
        resp = self.get(HOME, verify=False)
        resp.encoding = resp.apparent_encoding or "utf-8"
        soup = BeautifulSoup(resp.text, "lxml")

        alvo = date.strftime("%d/%m/%Y")
        datas = set()
        for p in soup.find_all("p"):
            txt = p.get_text(" ", strip=True)
            if "Vol." in txt or "BAIXAR" in txt:
                datas.update(DATE_RE.findall(txt))
        if alvo in datas:
            return CheckResult.sim(f"edição de {alvo}")
        return CheckResult.nao("sem edição para a data na lista de recentes")
