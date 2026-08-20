"""Consulta ao banco `normas` (MongoDB) para achar o documento mais recente
por origem, nas collections `raw` e `rawEduc`.

Regra de negócio: uma origem pode ter dados nas DUAS collections; a
"verdadeira" é aquela onde está o dado MAIS RECENTE (maior `data_emissao`,
string no formato DD/MM/AAAA).

Credenciais vêm de `config/db_config.py` (não versionado) ou da variável
de ambiente MONGODB_URI.
"""
from __future__ import annotations

import datetime as dt
import os
import sys
import unicodedata
from dataclasses import dataclass
from typing import Dict, List, Optional

# Permite importar config/ da raiz do projeto.
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from config.db_config import COLLECTIONS, DB_NORMAS, MONGODB_URI  # noqa: E402


def _norm(s: str) -> str:
    """Normaliza para casar origem ignorando acento e caixa."""
    s = unicodedata.normalize("NFKD", str(s))
    s = "".join(c for c in s if not unicodedata.combining(c))
    return s.strip().lower()


def _parse(s) -> Optional[dt.date]:
    try:
        return dt.datetime.strptime(str(s).strip(), "%d/%m/%Y").date()
    except Exception:
        return None


@dataclass
class DbResult:
    """Resultado da consulta de uma origem no banco."""
    latest: Dict[str, Optional[dt.date]]         # por collection
    collection: Optional[str]                    # collection autoritativa
    date: Optional[dt.date]                      # data mais recente global
    db_origem: Dict[str, Optional[str]]          # origem real casada por collection


DB_FINAL = "legalbot_platform"   # banco final (dado que chegou ao cliente)
COLL_NORM = "norm"


class NormasDB:
    def __init__(self, uri: str = MONGODB_URI):
        from pymongo import MongoClient, ReadPreference
        # Só fazemos leitura → secondaryPreferred mantém o relatório funcionando
        # mesmo se o cluster ficar sem primário (eleição/failover). Timeout
        # menor faz eventual indisponibilidade falhar rápido, sem travar minutos.
        self.client = MongoClient(
            uri, serverSelectionTimeoutMS=8000,
            read_preference=ReadPreference.SECONDARY_PREFERRED)
        self.db = self.client[DB_NORMAS]
        self.norm = self.client[DB_FINAL][COLL_NORM]
        self._maps: Dict[str, Dict[str, str]] = {}
        self._norm_map: Optional[Dict[str, str]] = None
        self._ever_cache: Dict[str, Optional[dt.datetime]] = {}
        self._emission_cache: Dict[str, Optional[dt.date]] = {}

    def _origem_map(self, col: str) -> Dict[str, str]:
        """{origem_normalizada: origem_real} para casar acento/caixa."""
        if col not in self._maps:
            self._maps[col] = {
                _norm(o): o for o in self.db[col].distinct("origem") if o
            }
        return self._maps[col]

    def resolve(self, col: str, origem: str) -> Optional[str]:
        return self._origem_map(col).get(_norm(origem))

    def latest(self, col: str, db_origem: str) -> Optional[dt.date]:
        dates = self.db[col].distinct("data_emissao", {"origem": db_origem})
        parsed = [p for p in (_parse(x) for x in dates) if p]
        return max(parsed) if parsed else None

    def lookup(self, origem: str) -> DbResult:
        latest: Dict[str, Optional[dt.date]] = {}
        db_origem: Dict[str, Optional[str]] = {}
        for col in COLLECTIONS:
            real = self.resolve(col, origem)
            db_origem[col] = real
            latest[col] = self.latest(col, real) if real else None

        # Collection autoritativa = a do dado mais recente.
        best_col, best_date = None, None
        for col in COLLECTIONS:
            d = latest[col]
            if d and (best_date is None or d > best_date):
                best_col, best_date = col, d
        return DbResult(latest=latest, collection=best_col, date=best_date,
                        db_origem=db_origem)

    # ------------------------------------------------------------------ #
    # Camada bruta (raw ∪ rawEduc) vs camada final (norm)
    # ------------------------------------------------------------------ #
    def _norm_origin_map(self) -> Dict[str, str]:
        if self._norm_map is None:
            self._norm_map = {
                _norm(o): o for o in self.norm.distinct("origin") if o
            }
        return self._norm_map

    def resolve_norm(self, origem: str) -> Optional[str]:
        return self._norm_origin_map().get(_norm(origem))

    def count_raw(self, origem: str, date: dt.date) -> int:
        """Nº de docs da camada bruta (raw + rawEduc) com data_emissao = date."""
        ds = date.strftime("%d/%m/%Y")
        total = 0
        for col in COLLECTIONS:
            real = self.resolve(col, origem)
            if real:
                total += self.db[col].count_documents(
                    {"origem": real, "data_emissao": ds})
        return total

    def count_norm(self, origem: str, date: dt.date) -> int:
        """Nº de docs no banco final (norm) com issuance_date no dia."""
        real = self.resolve_norm(origem)
        if not real:
            return 0
        day0 = dt.datetime(date.year, date.month, date.day)
        day1 = day0 + dt.timedelta(days=1)
        return self.norm.count_documents(
            {"origin": real, "issuance_date": {"$gte": day0, "$lt": day1}})

    # Campos de timestamp de ingestão variam por collection/doc.
    _TS_FIELDS = ["created_at", "data_captura", "last_modified"]

    def ingestion_ts(self, origem: str, date: dt.date) -> Optional[dt.datetime]:
        """Timestamp de ingestão dos docs da camada bruta PARA a data dada.

        Escopado por `data_emissao` (=date), então varre só os docs daquele
        dia (indexado) — rápido mesmo para origens com milhões de docs
        históricos. Retorna None se não houver ingestão na data. É o que
        importa para a visão "coletou de acordo com o site ou não".
        """
        ds = date.strftime("%d/%m/%Y")
        best = None
        group = {"_id": None}
        for f in self._TS_FIELDS:
            group[f] = {"$max": f"${f}"}
        for col in COLLECTIONS:
            real = self.resolve(col, origem)
            if not real:
                continue
            res = list(self.db[col].aggregate([
                {"$match": {"origem": real, "data_emissao": ds}},
                {"$group": group},
            ]))
            if not res:
                continue
            for f in self._TS_FIELDS:
                ts = res[0].get(f)
                if isinstance(ts, dt.datetime) and (best is None or ts > best):
                    best = ts
        return best

    def last_emission(self, origem: str) -> Optional[dt.date]:
        """Data de emissão (data_emissao) MAIS RECENTE presente no banco para a
        origem. Responde 'até que dia de edição temos dado' — coerente com o
        check raw por data (diferente de created_at/quando o spider rodou).
        Cacheado por origem (usa `latest()`, que faz distinct+parse)."""
        if origem in self._emission_cache:
            return self._emission_cache[origem]
        best = None
        for col in COLLECTIONS:
            real = self.resolve(col, origem)
            if not real:
                continue
            d = self.latest(col, real)
            if d and (best is None or d > best):
                best = d
        self._emission_cache[origem] = best
        return best

    def last_ingestion_ever(self, origem: str) -> Optional[dt.datetime]:
        """Timestamp da ÚLTIMA ingestão da origem (qualquer data).

        Custo alto (varre todos os docs da origem via `$match origem` + `$max`),
        pois não há índice (origem, timestamp). Use apenas como fallback para
        poucas linhas (spiders parados) — o resultado é cacheado por origem,
        já que independe da data checada.
        """
        if origem in self._ever_cache:
            return self._ever_cache[origem]
        best = None
        group = {"_id": None}
        for f in self._TS_FIELDS:
            group[f] = {"$max": f"${f}"}
        for col in COLLECTIONS:
            real = self.resolve(col, origem)
            if not real:
                continue
            res = list(self.db[col].aggregate([
                {"$match": {"origem": real}},
                {"$group": group},
            ], allowDiskUse=True))
            if not res:
                continue
            for f in self._TS_FIELDS:
                ts = res[0].get(f)
                if isinstance(ts, dt.datetime) and (best is None or ts > best):
                    best = ts
        self._ever_cache[origem] = best
        return best

    def ping(self) -> None:
        """Leitura leve para validar conectividade. Levanta exceção (ex.:
        ServerSelectionTimeoutError) se o cluster estiver indisponível —
        útil para falhar rápido quando o Twingate cai."""
        self.db["raw"].find_one({}, {"_id": 1})

    def close(self):
        self.client.close()
