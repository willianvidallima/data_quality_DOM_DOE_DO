"""CE/DOE - Diário Oficial do Estado do Ceará.

Portal: http://pesquisa.doe.seplag.ce.gov.br/doepesquisa/
Método: requests + bs4.

A página de últimas edições expõe de forma estável apenas a data do
"Último Diário publicado ( DD/MM/AAAA )". A lista completa é carregada por
JS e não vem no HTML. Como só verificamos hoje e ontem, usamos a data do
último diário como fronteira:
    alvo == último          -> Sim
    alvo  < último (recente)-> Sim (já publicado antes do mais recente)
    alvo  > último          -> Não (ainda não publicado)

Ressalva: um dia sem publicação (fim de semana/feriado) anterior ao último
pode gerar falso positivo. Aceitável para a verificação hoje/ontem; se
precisar de precisão total, migrar para a busca por data do portal.
"""
from __future__ import annotations

import datetime as dt
import re

from ..base import BaseSpider, CheckResult
from ..registry import register

HOME = (
    "http://pesquisa.doe.seplag.ce.gov.br/doepesquisa/"
    "sead.do?page=ultimasEdicoes&cmd=11&action=Ultimas"
)
ULTIMO_RE = re.compile(r"[Úú]ltimo Di[áa]rio publicado\s*\(\s*(\d{2}/\d{2}/\d{4})")


@register("CE/DOE")
class CeDoeSpider(BaseSpider):
    def check(self, date: dt.date) -> CheckResult:
        resp = self.get(HOME, verify=False)
        resp.encoding = resp.apparent_encoding or "utf-8"

        m = ULTIMO_RE.search(resp.text)
        if not m:
            return CheckResult.erro("não localizei a data do último diário")
        ultimo = dt.datetime.strptime(m.group(1), "%d/%m/%Y").date()

        if date > ultimo:
            return CheckResult.nao(f"último publicado em {ultimo:%d/%m/%Y}")
        return CheckResult.sim(f"último publicado em {ultimo:%d/%m/%Y}")
