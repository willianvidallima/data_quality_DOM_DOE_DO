"""Plataforma "diariooficialweb" (sdoe / cepe).

SPAs Angular servidos em `.../diariooficialweb/#/home?diario=<base64>`,
com backend REST público:
    {base}/diariooficial/public/home/existeDiario?codigoDiario=<id>&dataPublicacao=DD/MM/AAAA
que devolve texto puro "true"/"false".

Bases nesta plataforma: RN (deirn.sdoe.com.br, codigo=121),
PE (diariooficial.cepe.com.br, codigo=1). O `codigo` sai do parâmetro
`diario` da URL (base64: MTIx=121, MQ==1).

Atenção: o backend tem RATE LIMIT (HTTP 429, ~100 req/hora por IP no
escopo "home"). Tratamos 429 como ERRO (revisão/retry), não como Não.
"""
from __future__ import annotations

import datetime as dt
from typing import ClassVar

from ..base import BaseSpider, CheckResult

EXISTE = "{base}/diariooficial/public/home/existeDiario?codigoDiario={cod}&dataPublicacao={d}"


class SdoeSpider(BaseSpider):
    """Base sdoe/cepe. Subclasse define `base_url` e `codigo`."""
    base_url: ClassVar[str] = ""
    codigo: ClassVar[str] = ""

    def check(self, date: dt.date) -> CheckResult:
        d = date.strftime("%d/%m/%Y").replace("/", "%2F")
        url = EXISTE.format(base=self.base_url.rstrip("/"), cod=self.codigo, d=d)
        resp = self.get(url, headers={"Accept": "application/json, text/plain, */*"},
                        verify=False)
        if resp.status_code == 429:
            return CheckResult.erro("rate limit (429) — tentar novamente mais tarde")
        txt = resp.text.strip().lower()
        if txt == "true":
            return CheckResult.sim("existeDiario=true")
        if txt == "false":
            return CheckResult.nao("existeDiario=false")
        return CheckResult.erro(f"resposta inesperada: {resp.status_code} {txt[:40]}")
