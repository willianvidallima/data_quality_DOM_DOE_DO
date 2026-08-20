"""MG/DOE - Diário Oficial do Estado de Minas Gerais (Jornal Minas Gerais).

Portal: https://www.jornalminasgerais.mg.gov.br/  (SPA Angular)
Método: requests (API REST própria, sem autenticação necessária).

O endpoint /api/v1/Jornal/ObterUltimaEdicaoECalendarioParaHome retorna
`dados.dataPublicacaoUltimaEdicao` e `dados.edicoesCalendario[]` com
`dataPublicacao` (ISO). O calendário cobre o mês corrente, então basta
verificar se a data pesquisada consta entre as edições do calendário.
"""
from __future__ import annotations

import datetime as dt

from ..base import BaseSpider, CheckResult
from ..registry import register

API = ("https://www.jornalminasgerais.mg.gov.br/"
       "api/v1/Jornal/ObterUltimaEdicaoECalendarioParaHome")


@register("MG/DOE")
class MgDoeSpider(BaseSpider):
    def check(self, date: dt.date) -> CheckResult:
        resp = self.get(API, headers={
            "Accept": "application/json",
            "Referer": "https://www.jornalminasgerais.mg.gov.br/",
        }, verify=False)
        dados = resp.json().get("dados", {})

        datas = {e.get("dataPublicacao", "")[:10]
                 for e in dados.get("edicoesCalendario", [])}
        ultima = str(dados.get("dataPublicacaoUltimaEdicao", ""))[:10]
        if ultima:
            datas.add(ultima)

        alvo = date.strftime("%Y-%m-%d")
        if alvo in datas:
            return CheckResult.sim(f"edição de {date:%d/%m/%Y}")
        return CheckResult.nao("sem edição para a data no calendário")
