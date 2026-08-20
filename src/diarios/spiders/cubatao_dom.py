"""Cubatão-SP/DOM - Diário Oficial do Município de Cubatão.

Portal: https://diariooficial.cubatao.sp.gov.br/
Método: requests + bs4 (busca por data).

IMPORTANTE: a home só mostra as edições MAIS recentes (janela rolante), então
consultar uma data de dias atrás dava falso "Não". Usamos a busca por período
com data_inicio=data_fim=<dia>:
    /busca.php?q=&edicao=&secretaria=&data_inicio=AAAA-MM-DD&data_fim=AAAA-MM-DD
Cada resultado traz a data da edição num <span> (DD/MM/AAAA) e links
`index.php?edicao=N`. Se a data pesquisada aparecer nos resultados, há edição.
"""
from __future__ import annotations

import datetime as dt
import re

from bs4 import BeautifulSoup

from ..base import BaseSpider, CheckResult
from ..registry import register

SEARCH = ("https://diariooficial.cubatao.sp.gov.br/busca.php"
          "?q=&edicao=&secretaria=&data_inicio={d}&data_fim={d}")
DATE_RE = re.compile(r"^\s*\d{2}/\d{2}/\d{4}\s*$")


@register("Cubatao-SP/DOM")
class CubataoDomSpider(BaseSpider):
    def check(self, date: dt.date) -> CheckResult:
        resp = self.get(SEARCH.format(d=date.strftime("%Y-%m-%d")), verify=False)
        resp.encoding = resp.apparent_encoding or "utf-8"
        soup = BeautifulSoup(resp.text, "lxml")

        alvo = date.strftime("%d/%m/%Y")
        # Datas das edições nos resultados (spans curtos com só a data).
        datas = {
            el.get_text(strip=True)
            for el in soup.find_all("span")
            if DATE_RE.match(el.get_text())
        }
        if alvo in datas:
            return CheckResult.sim(f"edição de {alvo}")
        return CheckResult.nao("sem edição para a data na busca")
