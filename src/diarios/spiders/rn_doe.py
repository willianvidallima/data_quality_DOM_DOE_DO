"""RN/DOE - Diário Oficial do Estado do Rio Grande do Norte.

Portal: https://www.diariooficial.rn.gov.br/dei/dorn3/Default.aspx
Método: requests (HEAD direto no PDF).

O portal monta a URL do PDF do dia a partir da data escolhida (função
`abrirDO`/`abrirExtra` da página):
    normal: https://webdisk.diariooficial.rn.gov.br/Jornal/1<AAAA-MM-DD>.pdf
    extra : https://webdisk.diariooficial.rn.gov.br/Jornal/1<AAAA-MM-DD>E.pdf
Um HEAD que retorne 200 + application/pdf indica que a edição existe.
Verificamos normal E extra (ex.: segundas costumam ter só a extra).

Isso evita o backend `existeDiario` (sdoe), que tem rate limit agressivo.
"""
from __future__ import annotations

import datetime as dt

from ..base import BaseSpider, CheckResult
from ..registry import register

PDF = "https://webdisk.diariooficial.rn.gov.br/Jornal/1{d}{suf}.pdf"


@register("RN/DOE")
class RnDoeSpider(BaseSpider):
    def _existe(self, date: dt.date, suf: str) -> bool:
        url = PDF.format(d=date.strftime("%Y-%m-%d"), suf=suf)
        resp = self.session.head(url, timeout=30, verify=False, allow_redirects=True)
        ct = resp.headers.get("content-type", "")
        return resp.status_code == 200 and "application/pdf" in ct

    def check(self, date: dt.date) -> CheckResult:
        if self._existe(date, ""):
            return CheckResult.sim("edição normal")
        if self._existe(date, "E"):
            return CheckResult.sim("edição extra")
        return CheckResult.nao("sem PDF (normal nem extra) para a data")
