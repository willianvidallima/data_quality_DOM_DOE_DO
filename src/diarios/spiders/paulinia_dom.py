"""Paulínia-SP/DOM - Diário Oficial do Município de Paulínia.

Portal: https://www.paulinia.sp.gov.br/portal/diario-oficial  (plataforma instar)
Método: requests + bs4 (página renderizada no servidor).

Cada edição recente aparece com um link `/portal/diario-oficial/ver/<id>`
e uma data de publicação no formato "DD/MM/AAAA às HHhMM". Coletamos as
datas associadas a esses links de edição.
"""
from __future__ import annotations

import datetime as dt
import re

from bs4 import BeautifulSoup

from ..base import BaseSpider, CheckResult
from ..registry import register

HOME = "https://www.paulinia.sp.gov.br/portal/diario-oficial"
DATE_RE = re.compile(r"\d{2}/\d{2}/\d{4}")


@register("Paulinia-SP/DOM")
class PauliniaDomSpider(BaseSpider):
    def check(self, date: dt.date) -> CheckResult:
        resp = self.get(HOME, verify=False)
        resp.encoding = resp.apparent_encoding or "utf-8"
        soup = BeautifulSoup(resp.text, "lxml")

        alvo = date.strftime("%d/%m/%Y")
        datas = set()
        # Datas de publicação vêm em spans com "DD/MM/AAAA às HHhMM".
        for span in soup.find_all("span"):
            txt = span.get_text(" ", strip=True)
            if "às" in txt:
                datas.update(DATE_RE.findall(txt))
        if alvo in datas:
            return CheckResult.sim(f"edição de {alvo}")
        return CheckResult.nao("sem edição para a data na lista de recentes")
