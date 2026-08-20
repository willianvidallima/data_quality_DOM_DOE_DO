"""GO/DOE - Diário Oficial do Estado de Goiás.

Portal: https://diariooficial.abc.go.gov.br/  ·  Plataforma EGBA.
Método: Playwright (exemplo do engine) — fetch same-origin dentro do
browser, herdando headers/cookies/origem, mais resistente a bloqueio de
bot do que um GET cru. Ver `_egba.py` para detalhes da API.
"""
from __future__ import annotations

import datetime as dt

from ..base import CheckResult
from ..playwright_base import PlaywrightSpider
from ..registry import register
from . import _egba

HOME = "https://diariooficial.abc.go.gov.br"


@register("GO/DOE")
class GoDoeSpider(PlaywrightSpider):
    def check(self, date: dt.date) -> CheckResult:
        api = _egba.api_url(HOME, date)
        with self.page() as page:
            page.goto(HOME + "/", wait_until="domcontentloaded")
            data = page.evaluate(
                """async (url) => {
                    const r = await fetch(url, {headers: {'X-Requested-With': 'XMLHttpRequest'}});
                    try { return await r.json(); } catch (e) { return {erro: true, itens: []}; }
                }""",
                api,
            )
        return _egba.parse(data, date)
