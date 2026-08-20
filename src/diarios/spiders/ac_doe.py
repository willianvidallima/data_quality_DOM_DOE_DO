"""AC/DOE - Diário Oficial do Estado do Acre.

Portal: https://diario.ac.gov.br/
Método: requests + bs4 (site estático).

A home tem um formulário `buscaPorData` que faz POST na própria raiz com
o campo `data` no formato YYYYMMDD (jQuery UI datepicker dateFormat 'yymmdd').
Quando existe edição para a data, a página de resposta lista um link de
resultado `download.php?...` cujo texto contém "Caderno". O link do
cabeçalho "Última edição" está SEMPRE presente e não contém "Caderno",
por isso não interfere na verificação.
"""
from __future__ import annotations

import datetime as dt

from bs4 import BeautifulSoup

from ..base import BaseSpider, CheckResult
from ..registry import register


@register("AC/DOE")
class AcDoeSpider(BaseSpider):
    def check(self, date: dt.date) -> CheckResult:
        datestr = date.strftime("%Y%m%d")
        resp = self.get_post(datestr)
        soup = BeautifulSoup(resp.text, "lxml")

        resultados = [
            a.get_text(strip=True)
            for a in soup.find_all("a", href=True)
            if "download.php" in a["href"] and "Caderno" in a.get_text()
        ]
        if resultados:
            return CheckResult.sim(resultados[0])
        return CheckResult.nao("sem edição para a data")

    def get_post(self, datestr: str):
        import requests
        resp = self.session.post(
            "https://diario.ac.gov.br/",
            data={"data": datestr},
            timeout=30,
            verify=False,
        )
        if resp.status_code in self.BLOCK_CODES:
            raise requests.HTTPError(f"{resp.status_code} (bloqueio) em AC/DOE")
        resp.encoding = "utf-8"
        return resp
