"""Plataforma EGBA (compartilhada por vários diários estaduais).

Vários portais rodam a mesma plataforma da Imprensa Oficial da Bahia (EGBA),
expondo o endpoint JSON:
    {base}/apifront/portal/edicoes/edicoes_from_data/AAAA-MM-DD.json
Resposta: {"erro": bool, "itens": [{"data": "DD/MM/AAAA", "numero": ...}]}

Bases confirmadas nesta plataforma: BA, GO, AP, MT.

Este módulo concentra a montagem da URL e o parsing do resultado, para que
cada spider concreto seja só `base_url` + engine (requests ou playwright).
"""
from __future__ import annotations

import datetime as dt
from typing import ClassVar, Optional

from ..base import BaseSpider, CheckResult

API_PATH = "/apifront/portal/edicoes/edicoes_from_data/{d}.json"


class EgbaRequestsSpider(BaseSpider):
    """Base para diários EGBA acessados via requests.

    Subclasse só precisa definir `base_url` e registrar com @register.
    """
    base_url: ClassVar[str] = ""

    def check(self, date: dt.date) -> CheckResult:
        resp = self.get(api_url(self.base_url, date), headers={
            "Accept": "application/json",
            "X-Requested-With": "XMLHttpRequest",
        }, verify=False)
        return parse(resp.json(), date)


def api_url(base_url: str, date: dt.date) -> str:
    return base_url.rstrip("/") + API_PATH.format(d=date.strftime("%Y-%m-%d"))


def parse(data: Optional[dict], date: dt.date) -> CheckResult:
    itens = (data or {}).get("itens") or []
    alvo = date.strftime("%d/%m/%Y")
    for it in itens:
        if str(it.get("data", "")).strip() == alvo:
            return CheckResult.sim(f"edição nº {it.get('numero')}")
    if itens:
        return CheckResult.sim(f"{len(itens)} edição(ões)")
    return CheckResult.nao("sem edição para a data")
