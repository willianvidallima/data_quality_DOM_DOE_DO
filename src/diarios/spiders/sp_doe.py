"""SP/DOE - Diário Oficial do Estado de São Paulo (Imprensa Oficial).

Portal: https://www.doe.sp.gov.br/  (SPA React)
Método: requests (API pública `do-api-web-search`).

O DOE-SP tem 4 cadernos (journals) e cada caderno tem seções (sections),
com as matérias dentro. Fluxo:
  1. /v2/journals?date=AAAA-M-D          -> cadernos daquela data
  2. /v2/sections?journalId=<id>         -> seções do caderno
  3. /v2/summary/list?Date=..&JournalId=..&SectionId=..&name=publications
     -> `pages` > 0 (ou publications não vazio) indica que há matérias.
Se QUALQUER seção de QUALQUER caderno tiver matérias na data, há diário.
Fazemos short-circuit no primeiro documento encontrado.

Obs: a data vai SEM zero à esquerda no mês/dia (ex.: 2026-7-2).
"""
from __future__ import annotations

import datetime as dt

from ..base import BaseSpider, CheckResult
from ..registry import register

API = "https://do-api-web-search.doe.sp.gov.br"
HEADERS = {
    "Accept": "application/json",
    "Origin": "https://doe.sp.gov.br",
    "Referer": "https://doe.sp.gov.br/",
}


@register("SP/DOE")
class SpDoeSpider(BaseSpider):
    def _fmt(self, date: dt.date) -> str:
        return f"{date.year}-{date.month}-{date.day}"  # sem zero à esquerda

    def check(self, date: dt.date) -> CheckResult:
        d = self._fmt(date)
        journals = self.get(f"{API}/v2/journals?date={d}", headers=HEADERS,
                            verify=False).json().get("items", [])
        for j in journals:
            jid = j.get("id")
            sections = self.get(f"{API}/v2/sections?journalId={jid}",
                                headers=HEADERS, verify=False).json().get("items", [])
            for s in sections:
                url = (f"{API}/v2/summary/list?Date={d}&JournalId={jid}"
                       f"&SectionId={s.get('id')}&name=publications")
                data = self.get(url, headers=HEADERS, verify=False).json()
                if data.get("pages", 0) > 0 or data.get("publications"):
                    return CheckResult.sim(f"documentos no caderno {j.get('name')}")
        return CheckResult.nao("nenhum documento em nenhum caderno/seção")
