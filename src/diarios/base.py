"""Núcleo do framework de verificação de diários oficiais.

Cada spider verifica, para uma dada base, se existe diário oficial
publicado em uma data específica. O resultado é sempre um dos valores
de `Status` (SIM / NAO / ERRO / NA).
"""
from __future__ import annotations

import datetime as dt
from dataclasses import dataclass, field
from enum import Enum
from typing import ClassVar, Dict, List, Optional

import requests

# User-Agent de navegador real: muitos portais gov.br bloqueiam UA de bot.
DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8",
}

REQUEST_TIMEOUT = 30


class Status(str, Enum):
    SIM = "Sim"       # diário encontrado para a data
    NAO = "Não"       # site acessível, mas sem diário para a data
    ERRO = "Erro"     # falha ao acessar/parsear (precisa revisão manual)
    NA = "-"          # não verificado


@dataclass
class CheckResult:
    """Resultado da verificação de uma base para uma data."""
    status: Status
    detail: str = ""

    @classmethod
    def sim(cls, detail: str = "") -> "CheckResult":
        return cls(Status.SIM, detail)

    @classmethod
    def nao(cls, detail: str = "") -> "CheckResult":
        return cls(Status.NAO, detail)

    @classmethod
    def erro(cls, detail: str = "") -> "CheckResult":
        return cls(Status.ERRO, detail)


@dataclass
class BaseSpider:
    """Classe base. Cada base concreta herda e implementa `check`.

    Atributos preenchidos pelo runner a partir da planilha:
      origem  -> ex: "AC/DOE"
      url     -> URL do portal
    """
    origem: str = ""
    url: str = ""

    _session: Optional[requests.Session] = field(default=None, repr=False)

    # "requests" (padrão) ou "playwright". ClassVar para não virar campo do
    # dataclass — assim subclasses (ex: PlaywrightSpider) podem sobrescrever
    # sem serem apagadas pelo __init__ gerado.
    engine: ClassVar[str] = "requests"

    # ------------------------------------------------------------------ #
    # Infra compartilhada
    # ------------------------------------------------------------------ #
    @property
    def session(self) -> requests.Session:
        if self._session is None:
            self._session = requests.Session()
            self._session.headers.update(DEFAULT_HEADERS)
        return self._session

    # Códigos que indicam bloqueio / indisponibilidade do site (não é
    # "sem edição") — devem virar ERRO → "verificação manual" no relatório.
    BLOCK_CODES = {401, 403, 407, 408, 429, 500, 502, 503, 504}

    def get(self, url: Optional[str] = None, **kwargs) -> requests.Response:
        kwargs.setdefault("timeout", REQUEST_TIMEOUT)
        kwargs.setdefault("verify", True)
        resp = self.session.get(url or self.url, **kwargs)
        if resp.status_code in self.BLOCK_CODES:
            raise requests.HTTPError(
                f"{resp.status_code} ao acessar {resp.url}", response=resp)
        return resp

    # ------------------------------------------------------------------ #
    # Contrato que cada spider concreto implementa
    # ------------------------------------------------------------------ #
    def check(self, date: dt.date) -> CheckResult:  # pragma: no cover
        raise NotImplementedError(
            f"Spider de {self.origem!r} não implementou check()"
        )

    def check_dates(self, dates: List[dt.date]) -> Dict[dt.date, CheckResult]:
        """Verifica várias datas reaproveitando a mesma sessão."""
        out: Dict[dt.date, CheckResult] = {}
        for d in dates:
            try:
                out[d] = self.check(d)
            except Exception as exc:  # noqa: BLE001 - queremos capturar tudo
                out[d] = CheckResult.erro(f"{type(exc).__name__}: {exc}")
        return out
