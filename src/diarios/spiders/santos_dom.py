"""Santos-SP/DOM - Diário Oficial do Município de Santos.

Portal: https://diariooficial.santos.sp.gov.br/
Método: requests (leitura por data).

IMPORTANTE: a home só mostra as edições recentes (janela rolante), o que dava
falso "Não" ao checar datas de dias atrás. Usamos a página de leitura por data:
    /edicoes/leitura/mobile/AAAA-MM-DD/1
Quando há edição, o visor carrega uma miniatura por página (`miniatura-do.png`,
dezenas delas); quando não há, a página vem só com os logos e um modal de erro.
Contar as miniaturas discrimina de forma robusta: >0 = há edição.
"""
from __future__ import annotations

import datetime as dt

from bs4 import BeautifulSoup

from ..base import BaseSpider, CheckResult
from ..registry import register

URL = "https://diariooficial.santos.sp.gov.br/edicoes/leitura/mobile/{d}/1"


@register("Santos-SP/DOM")
class SantosDomSpider(BaseSpider):
    def check(self, date: dt.date) -> CheckResult:
        resp = self.get(URL.format(d=date.strftime("%Y-%m-%d")), verify=False)
        resp.encoding = resp.apparent_encoding or "utf-8"
        soup = BeautifulSoup(resp.text, "lxml")

        # Uma miniatura (placeholder) por página do diário.
        paginas = [
            img for img in soup.find_all("img")
            if "miniatura-do" in (img.get("src") or "")
        ]
        if paginas:
            return CheckResult.sim(f"{len(paginas)} página(s)")
        return CheckResult.nao("sem edição para a data")
