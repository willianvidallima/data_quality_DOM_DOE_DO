"""SaoFranciscoConde-BA/DOM - Diário Oficial de São Francisco do Conde.

Portal: https://pmsaofranciscodocondeba.imprensaoficial.org/ultimos-diarios/
Método: Playwright.

A listagem "Últimos Diários" é renderizada por um embed Knack (no-code)
dentro de um iframe (`imprensaoficial.knack.com/send#...`), que demora a
carregar. Esperamos a tabela popular, lemos as células da coluna "Data"
(td no formato DD/MM/AAAA) dentro desse iframe e verificamos a data
pesquisada.
"""
from __future__ import annotations

import datetime as dt

from ..base import CheckResult
from ..playwright_base import PlaywrightSpider
from ..registry import register

HOME = "https://pmsaofranciscodocondeba.imprensaoficial.org/ultimos-diarios/"
# JS: coleta textos de <td> que sejam exatamente uma data DD/MM/AAAA.
JS_CELLS = (
    "els => els.map(e => e.textContent.trim())"
    ".filter(t => /^\\d{2}\\/\\d{2}\\/\\d{4}$/.test(t))"
)


@register("SaoFranciscoConde-BA/DOM")
class SaoFranciscoCondeDomSpider(PlaywrightSpider):
    def check(self, date: dt.date) -> CheckResult:
        alvo = date.strftime("%d/%m/%Y")
        datas: set[str] = set()
        with self.page() as page:
            page.goto(HOME, wait_until="domcontentloaded")
            # O embed Knack carrega devagar; aguardamos a tabela popular.
            for _ in range(15):
                page.wait_for_timeout(2000)
                fr = next((f for f in page.frames
                           if "knack.com/send" in (f.url or "")), None)
                if not fr:
                    continue
                try:
                    cells = fr.eval_on_selector_all("td", JS_CELLS)
                except Exception:
                    cells = []
                if cells:
                    datas = set(cells)
                    break

        if not datas:
            return CheckResult.erro("tabela Knack não carregou a tempo")
        if alvo in datas:
            return CheckResult.sim(f"edição de {alvo}")
        return CheckResult.nao("sem edição para a data na lista de recentes")
