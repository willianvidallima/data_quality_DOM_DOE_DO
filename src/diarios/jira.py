"""Consulta o status atual dos cards no Jira (fonte da verdade do status).

Evita depender da edição manual da coluna `status_jira` da planilha. Lê as
credenciais de variáveis de ambiente (JIRA_URL/JIRA_EMAIL/JIRA_TOKEN) ou de
um arquivo .env (padrão: o já configurado na máquina). Nunca versiona token.

Regra do processo DQ: só `CONCLUÍDO` é "saudável" (elegível); qualquer outro
status (EXECUTANDO, CODE REVIEW, ATUALIZAÇÃO NECESSÁRIA, EM PAUSA, BACKLOG,
DESENVOLVIMENTO, PRODUÇÃO...) é dev/infra → manutenção.
"""
from __future__ import annotations

import base64
import json
import os
import urllib.parse
import urllib.request
from typing import Dict, List, Optional

# Caminho do .env já configurado na máquina (pode ser sobrescrito por env var).
DEFAULT_ENV_PATH = os.environ.get(
    "JIRA_ENV_PATH", r"C:\Users\willi\validacao_bases_engenharia_de_dados\.env")


def _load_env() -> Dict[str, str]:
    """Variáveis de ambiente têm prioridade; senão lê do arquivo .env."""
    keys = ("JIRA_URL", "JIRA_EMAIL", "JIRA_TOKEN")
    env = {k: os.environ[k] for k in keys if os.environ.get(k)}
    if not all(k in env for k in keys) and os.path.exists(DEFAULT_ENV_PATH):
        with open(DEFAULT_ENV_PATH, encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line and "=" in line and not line.startswith("#"):
                    k, v = line.split("=", 1)
                    env.setdefault(k.strip(), v.strip())
    return env


class Jira:
    def __init__(self):
        env = _load_env()
        missing = [k for k in ("JIRA_URL", "JIRA_EMAIL", "JIRA_TOKEN")
                   if not env.get(k)]
        if missing:
            raise RuntimeError(f"Credenciais Jira ausentes: {missing}")
        self.url = env["JIRA_URL"].rstrip("/")
        self.auth = base64.b64encode(
            f"{env['JIRA_EMAIL']}:{env['JIRA_TOKEN']}".encode()).decode()

    def _get(self, path: str) -> dict:
        req = urllib.request.Request(
            self.url + path,
            headers={"Authorization": f"Basic {self.auth}",
                     "Accept": "application/json"})
        return json.loads(urllib.request.urlopen(req, timeout=20).read())

    def status(self, bw: str) -> Optional[str]:
        """Status atual de um card (ex: 'CONCLUÍDO'). None em caso de falha."""
        try:
            data = self._get(f"/rest/api/3/issue/{bw}?fields=status")
            return (data.get("fields", {}).get("status") or {}).get("name")
        except Exception:
            return None

    def issue(self, bw: str) -> Dict[str, Optional[str]]:
        """{'status': nome, 'assignee': nome de quem está no card}.

        assignee = responsável atual (para indagar direto em caso de dúvida);
        None se o card não tem ninguém atribuído. {} em caso de falha.
        """
        try:
            data = self._get(f"/rest/api/3/issue/{bw}?fields=status,assignee")
            f = data.get("fields", {})
            status = (f.get("status") or {}).get("name")
            assignee = (f.get("assignee") or {}).get("displayName")
            return {"status": status, "assignee": assignee}
        except Exception:
            return {}

    def statuses(self, bws: List[str]) -> Dict[str, str]:
        """Retorna {BW: status_name} para as chaves dadas (uma chamada por card;
        a busca em lote /search foi descontinuada — 410 Gone)."""
        out: Dict[str, str] = {}
        for b in bws:
            b = str(b).strip()
            if not b.startswith("BW-"):
                continue
            st = self.status(b)
            if st:
                out[b] = st
        return out

    def details(self, bws: List[str]) -> Dict[str, Dict[str, Optional[str]]]:
        """Retorna {BW: {'status': ..., 'assignee': ...}} (uma chamada por card).

        Usado pelo relatório para mostrar o responsável do card ao lado do
        diagnóstico das bases com inconsistência.
        """
        out: Dict[str, Dict[str, Optional[str]]] = {}
        for b in bws:
            b = str(b).strip()
            if not b.startswith("BW-"):
                continue
            info = self.issue(b)
            if info.get("status") or info.get("assignee"):
                out[b] = info
        return out
