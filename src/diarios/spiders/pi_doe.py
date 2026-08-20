"""PI/DOE - Diário Oficial do Estado do Piauí.

Portal: https://www.diario.pi.gov.br/doe/
Método: Playwright.

A listagem é um DataTables alimentado por /doe/Api/listardiarios.json, mas
esse endpoint exige os parâmetros do DataTables (retorna 500 sem eles).
Em vez de reconstruí-los, renderizamos a página e lemos as linhas já
montadas da tabela de diários, no formato "<numero>/AAAA [SUPLEMENTAR]
DD/MM/AAAA". Coletamos as datas dessas linhas e verificamos a data alvo.
"""
from __future__ import annotations

import datetime as dt
import re

from ..base import CheckResult
from ..playwright_base import PlaywrightSpider
from ..registry import register

HOME = "https://www.diario.pi.gov.br/doe/"
# Linha de edição: número/ano ... data
ROW_RE = re.compile(r"\d+/\d{4}.*?(\d{2}/\d{2}/\d{4})")


@register("PI/DOE")
class PiDoeSpider(PlaywrightSpider):
    def check(self, date: dt.date) -> CheckResult:
        with self.page() as page:
            try:
                page.goto(HOME, wait_until="domcontentloaded")
            except Exception:
                pass  # página faz requests contínuos; seguimos após render inicial
            page.wait_for_timeout(6000)
            rows = page.eval_on_selector_all(
                "table tbody tr", "trs => trs.map(t => t.innerText.trim())"
            )

        alvo = date.strftime("%d/%m/%Y")
        datas = set()
        for row in rows:
            m = ROW_RE.search(row.replace("\n", " "))
            if m:
                datas.add(m.group(1))
        if alvo in datas:
            return CheckResult.sim(f"edição de {alvo}")
        return CheckResult.nao("sem edição para a data na tabela de recentes")
