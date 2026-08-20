"""Vitória-ES/DOM - Diário Oficial do Município de Vitória.

Portal: https://diariooficial.vitoria.es.gov.br/  (ASP.NET)
Método: requests + bs4 (home renderizada no servidor).

A home lista as edições recentes com o texto "Diário Oficial publicado
em DD/MM/AAAA". Coletamos essas datas e verificamos a data pesquisada.
"""
from __future__ import annotations

import datetime as dt
import re

from ..base import BaseSpider, CheckResult
from ..registry import register

HOME = "https://diariooficial.vitoria.es.gov.br/"
PUB_RE = re.compile(r"publicado em\s*(\d{2}/\d{2}/\d{4})", re.IGNORECASE)


@register("Vitória-ES/DOM")
class VitoriaDomSpider(BaseSpider):
    def check(self, date: dt.date) -> CheckResult:
        resp = self.get(HOME, verify=False)
        resp.encoding = resp.apparent_encoding or "utf-8"

        alvo = date.strftime("%d/%m/%Y")
        datas = set(PUB_RE.findall(resp.text))
        if alvo in datas:
            return CheckResult.sim(f"edição de {alvo}")
        return CheckResult.nao("sem edição para a data na lista de recentes")
