"""PB/DOE - Diário Oficial do Estado da Paraíba (A União).

Portal: https://auniao.pb.gov.br/doe/edicoes-recentes
Método: requests (HEAD na URL datada da edição).

A lista de "edições recentes" é rolante/paginada (a edição de um dia mais
antigo sai da página 1), o que dava falso "Não". Em vez disso usamos a URL
datada e previsível de cada edição:
    /servicos/doe/AAAA/<mês-por-extenso>/diario-oficial-DD-MM-AAAA-portal.pdf/view
Um HEAD 200 = há edição na data; 404 = não há. Robusto para qualquer data,
sem depender de paginação.
"""
from __future__ import annotations

import datetime as dt

from ..base import BaseSpider, CheckResult
from ..registry import register

MESES = ["janeiro", "fevereiro", "março", "abril", "maio", "junho", "julho",
         "agosto", "setembro", "outubro", "novembro", "dezembro"]
URL = ("https://auniao.pb.gov.br/servicos/doe/{ano}/{mes}/"
       "diario-oficial-{d:%d-%m-%Y}-portal.pdf/view")


@register("PB/DOE")
class PbDoeSpider(BaseSpider):
    def check(self, date: dt.date) -> CheckResult:
        import requests
        url = URL.format(ano=date.year, mes=MESES[date.month - 1], d=date)
        resp = self.session.head(url, timeout=30, verify=False,
                                 allow_redirects=True)
        if resp.status_code == 200:
            return CheckResult.sim("edição publicada na data")
        if resp.status_code in self.BLOCK_CODES:
            raise requests.HTTPError(f"{resp.status_code} (bloqueio) em PB/DOE")
        return CheckResult.nao(f"sem edição (HTTP {resp.status_code})")
