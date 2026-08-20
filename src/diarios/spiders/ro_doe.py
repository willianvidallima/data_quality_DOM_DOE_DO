"""RO/DOE - Diário Oficial do Estado de Rondônia (DIOF).

Portal: https://diof.ro.gov.br/
Método: requests + bs4 (home renderizada no servidor).

A home lista as edições recentes com links de PDF no padrão
    /data/uploads/AAAA/MM/DOE-DD-MM-AAAA[-SUPLEMENTAR].pdf
Coletamos as datas desses links (incluindo suplementares) e verificamos
se a data pesquisada está entre elas.
"""
from __future__ import annotations

import datetime as dt
import re

from ..base import BaseSpider, CheckResult
from ..registry import register

HOME = "https://diof.ro.gov.br/"
PDF_RE = re.compile(r"DOE-(\d{2})-(\d{2})-(\d{4})(?:-SUPLEMENTAR)?\.pdf", re.IGNORECASE)


@register("RO/DOE")
class RoDoeSpider(BaseSpider):
    def check(self, date: dt.date) -> CheckResult:
        resp = self.get(HOME, verify=False)
        resp.encoding = resp.apparent_encoding or "utf-8"

        datas = {f"{y}-{m}-{d}" for d, m, y in PDF_RE.findall(resp.text)}
        alvo = date.strftime("%Y-%m-%d")
        if alvo in datas:
            return CheckResult.sim(f"edição de {date:%d/%m/%Y}")
        return CheckResult.nao("sem edição para a data na lista de recentes")
