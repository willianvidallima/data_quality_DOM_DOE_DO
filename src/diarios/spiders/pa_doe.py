"""PA/DOE - Diário Oficial do Estado do Pará (IOEPA).

Portal: https://www.ioepa.com.br/portal/
Método: requests (HEAD direto no PDF).

O portal publica o diário do dia num caminho previsível:
    https://www.ioepa.com.br/pages/AAAA/AAAA.MM.DD.DOE.pdf
(a home carrega inclusive a prévia .jpg com o mesmo padrão). Um HEAD que
retorne 200 + application/pdf indica que a edição existe.
"""
from __future__ import annotations

import datetime as dt

from ..base import BaseSpider, CheckResult
from ..registry import register

PDF = "https://www.ioepa.com.br/pages/{y}/{y}.{m:02d}.{d:02d}.DOE.pdf"


@register("PA/DOE")
class PaDoeSpider(BaseSpider):
    def check(self, date: dt.date) -> CheckResult:
        url = PDF.format(y=date.year, m=date.month, d=date.day)
        resp = self.session.head(url, headers={
            "Referer": "https://www.ioepa.com.br/portal/",
        }, timeout=30, verify=False, allow_redirects=True)
        ct = resp.headers.get("content-type", "")
        if resp.status_code == 200 and "application/pdf" in ct:
            return CheckResult.sim("PDF do dia disponível")
        return CheckResult.nao("sem PDF para a data")
