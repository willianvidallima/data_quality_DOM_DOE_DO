"""Registro de spiders por Origem (ex: "AC/DOE").

Cada spider concreto se registra com o decorador @register("XX/DOE").
O runner consulta REGISTRY para instanciar o spider certo de cada linha
da planilha. Bases ainda não implementadas simplesmente não aparecem aqui
e são marcadas como não verificadas na saída.
"""
from __future__ import annotations

from typing import Dict, Type

from .base import BaseSpider

REGISTRY: Dict[str, Type[BaseSpider]] = {}


def register(origem: str):
    def _wrap(cls: Type[BaseSpider]) -> Type[BaseSpider]:
        REGISTRY[origem.strip().upper()] = cls
        return cls
    return _wrap


def get_spider(origem: str):
    return REGISTRY.get(origem.strip().upper())


def load_all_spiders() -> None:
    """Importa o pacote de spiders para acionar os decoradores @register."""
    from . import spiders  # noqa: F401
