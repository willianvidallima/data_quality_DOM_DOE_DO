#!/usr/bin/env python3
"""Execução diária do relatório DQ de diários oficiais (dia anterior).

Entrypoint pensado para AGENDAMENTO em servidor. Roda o relatório completo
(site x raw x norm x status do Jira ao vivo) para ONTEM, salva o log e
propaga o exit code:
    0 = ok
    2 = banco (Mongo) indisponível — provável Twingate/VPN caído
    1 = outro erro

Uso:
    python scripts/dq_daily.py                # ontem (padrão)
    python scripts/dq_daily.py 2026-08-03     # data específica (teste/manual)

O relatório sai em output/dq_report_AAAA-MM-DD_HHhMM.xlsx e o log em
logs/dq_daily_AAAA-MM-DD.log.

------------------------------------------------------------------------
CONFIGURAÇÃO NO SERVIDOR (importante)
------------------------------------------------------------------------
As credenciais NÃO ficam no código. Defina como variáveis de ambiente
(o código prefere env vars; o arquivo .env local é só fallback da máquina
do dev):

    MONGODB_URI   = mongodb+srv://...          (banco normas / legalbot_platform)
    JIRA_URL      = https://legal-bot.atlassian.net
    JIRA_EMAIL    = <email>
    JIRA_TOKEN    = <api token>

Requisitos: acesso ao Mongo (VPN/Twingate ou rede) e ao Jira. Playwright
precisa do Chromium instalado (python -m playwright install chromium).

AGENDAMENTO
  - Linux (cron), todo dia às 08:00:
        0 8 * * *  cd /caminho/projeto && /usr/bin/python3 scripts/dq_daily.py >> logs/cron.log 2>&1
  - Windows (Agendador de Tarefas): ação "Iniciar programa"
        Programa:   python
        Argumentos: scripts\\dq_daily.py
        Iniciar em: C:\\...\\Analise de dados gerais - DQ
"""
from __future__ import annotations

import datetime as dt
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOG_DIR = os.path.join(ROOT, "logs")


def main() -> int:
    if len(sys.argv) > 1:
        alvo = dt.datetime.strptime(sys.argv[1], "%Y-%m-%d").date()
    else:
        alvo = dt.date.today() - dt.timedelta(days=1)  # ontem
    d = alvo.strftime("%Y-%m-%d")

    os.makedirs(LOG_DIR, exist_ok=True)
    log_path = os.path.join(LOG_DIR, f"dq_daily_{d}.log")

    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    cmd = [sys.executable, "-W", "ignore", "-m", "src.diarios.runner",
           "--report", "--dates", d]

    inicio = dt.datetime.now()
    header = (f"=== DQ diário {alvo:%d/%m/%Y} — início "
              f"{inicio:%d/%m/%Y %H:%M:%S} ===\n")

    def emit(log, text):
        # O log é sempre UTF-8 (completo). O eco no console é best-effort:
        # em consoles Windows (cp1252) emojis/box-chars quebrariam o write,
        # então tratamos o UnicodeEncodeError sem interromper a gravação.
        log.write(text)
        log.flush()
        try:
            sys.stdout.write(text)
        except UnicodeEncodeError:
            enc = sys.stdout.encoding or "ascii"
            sys.stdout.write(text.encode(enc, "replace").decode(enc, "replace"))
        sys.stdout.flush()

    rc = 1
    with open(log_path, "w", encoding="utf-8") as log:
        emit(log, header)
        try:
            # Streaming linha-a-linha: log ao vivo (dá pra `tail -f`) e robusto
            # mesmo se o processo sair cedo (ex.: fast-fail de banco).
            proc = subprocess.Popen(
                cmd, cwd=ROOT, env=env, text=True,
                encoding="utf-8", errors="replace", bufsize=1,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            for line in proc.stdout:
                emit(log, line)
            rc = proc.wait()
        except Exception as exc:  # noqa: BLE001
            emit(log, f"\n[wrapper] ERRO ao executar: {type(exc).__name__}: {exc}\n")
        dur = (dt.datetime.now() - inicio).total_seconds()
        emit(log, f"=== fim (exit {rc}, {dur:.0f}s) ===\n")

    return rc


if __name__ == "__main__":
    raise SystemExit(main())
