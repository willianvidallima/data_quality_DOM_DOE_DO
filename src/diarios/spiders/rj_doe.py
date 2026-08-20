"""RJ/DOE - Diário Oficial do Estado do Rio de Janeiro (IOERJ).

Portal: https://www.ioerj.com.br/portal/modules/conteudoonline/do_seleciona_data.php
Método: requests + bs4.

A página exibe um calendário do mês corrente onde cada dia COM edição é um
link `do_seleciona_edicao.php?data=<base64>`, e o base64 decodifica para
AAAAMMDD. Coletamos essas datas e verificamos se a data pesquisada está
entre os dias com edição.
"""
from __future__ import annotations

import base64
import datetime as dt
import re

from ..base import BaseSpider, CheckResult
from ..registry import register

HOME = "https://www.ioerj.com.br/portal/modules/conteudoonline/do_seleciona_data.php"
B64_RE = re.compile(r"do_seleciona_edicao\.php\?data=([A-Za-z0-9+/=]+)")


@register("RJ/DOE")
class RjDoeSpider(BaseSpider):
    def check(self, date: dt.date) -> CheckResult:
        resp = self.get(HOME, verify=False)
        resp.encoding = "utf-8"

        datas = set()
        for b in set(B64_RE.findall(resp.text)):
            try:
                datas.add(base64.b64decode(b).decode("ascii", "ignore"))
            except Exception:
                pass
        alvo = date.strftime("%Y%m%d")
        if alvo in datas:
            return CheckResult.sim(f"edição de {date:%d/%m/%Y}")
        return CheckResult.nao("dia sem edição no calendário do mês")
