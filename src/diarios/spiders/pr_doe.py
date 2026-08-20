"""PR/DOE - Diário Oficial do Estado do Paraná (DIOE).

Portal de consulta: https://www.dioe.pr.gov.br/listagem  ·  Plataforma EGBA.
Método: requests (endpoint de todas as edições).

O spider do PR passou a capturar QUALQUER tipo de diário (Executivo,
Assembleia, Suplemento de Concursos, Comércio/Indústria etc.), então a
verificação de site também deve considerar todos os tipos. Usamos:
    /apifront/portal/edicoes/ultimas_edicoes.json?sem_limite=1&todos=1
(`todos=1` = todos os tipos; `sem_limite=1` = histórico completo, ~15k itens
com `data` DD/MM/AAAA). Sem o antigo `edicoes_from_data`, que via só o
diário principal e dava falso "Não" nos dias com apenas suplemento.

O JSON é grande (~3 MB); cacheamos por instância (check_dates reaproveita).
"""
from __future__ import annotations

import datetime as dt
from typing import Optional, Set

from ..base import BaseSpider, CheckResult
from ..registry import register

URL = ("https://www.dioe.pr.gov.br/apifront/portal/edicoes/"
       "ultimas_edicoes.json?sem_limite=1&todos=1")


@register("PR/DOE")
class PrDoeSpider(BaseSpider):
    _datas: Optional[Set[str]] = None

    def _load(self) -> Set[str]:
        if self._datas is None:
            resp = self.get(URL, headers={
                "Accept": "application/json",
                "X-Requested-With": "XMLHttpRequest",
                "Referer": "https://www.dioe.pr.gov.br/listagem",
            }, verify=False)
            itens = resp.json().get("itens", [])
            self._datas = {str(it.get("data", "")).strip() for it in itens}
        return self._datas

    def check(self, date: dt.date) -> CheckResult:
        alvo = date.strftime("%d/%m/%Y")
        if alvo in self._load():
            return CheckResult.sim("edição (qualquer tipo) na data")
        return CheckResult.nao("sem edição (nenhum tipo) para a data")
