"""Relatório DQ rico (uma aba por data), no formato do dq_check de referência.

Cruza 4 sinais por origem/dia:
  - Site tem edição?      -> nossos spiders (camada de verificação)
  - Spider ingeriu? (raw) -> contagem em raw ∪ rawEduc (data_emissao = dia)
  - Chegou no cliente? (norm) -> contagem em legalbot_platform.norm (issuance_date)
  - Status Jira           -> coluna da planilha de entrada

Regra de saúde do spider (definida pelo usuário): SAUDÁVEL = apenas
"CONCLUÍDO"; qualquer outro status é considerado "em manutenção".
"""
from __future__ import annotations

import datetime as dt
import unicodedata
from typing import List

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

from .base import Status

# Farol (decisão da gestão): baseado em INGESTÃO + status do Jira.
#   🟢 CONCLUÍDO e teve ingestão (ou portal sem edição no dia)
#   🟡 status ≠ CONCLUÍDO e teve ingestão
#   🔴 publicou mas NÃO teve ingestão (ou banco indisponível)
RED, YELLOW, GREEN = "🔴", "🟡", "🟢"
CAT_ORDER = [RED, YELLOW, GREEN]
CAT_LABEL = {
    RED: "🔴 Sem ingestão / pendência",
    YELLOW: "🟡 Ingeriu — status ≠ Concluído",
    GREEN: "🟢 OK",
}
CAT_FILL = {
    RED: PatternFill("solid", fgColor="F4CCCC"),
    YELLOW: PatternFill("solid", fgColor="FCE5CD"),
    GREEN: PatternFill("solid", fgColor="D9EAD3"),
}
HEADER_FILL = PatternFill("solid", fgColor="434343")
SECTION_FILL = PatternFill("solid", fgColor="D9D9D9")

HEADERS = [
    "Status", "Data", "Origem (Spider)", "Site tem edição?",
    "Spider ingeriu?\n(raw)", "Chegou no cliente?\n(norm)",
    "Diagnóstico", "Última ingestão",
]


def _healthy(jira: str) -> bool:
    s = unicodedata.normalize("NFKD", str(jira or ""))
    s = "".join(c for c in s if not unicodedata.combining(c)).strip().upper()
    return s == "CONCLUIDO"


def _classify(site: Status, raw, norm, jira: str, db_ok: bool = True):
    """Farol por INGESTÃO + status do Jira (regra da gestão):
      🟢 CONCLUÍDO e teve ingestão  (ou portal sem edição no dia)
      🟡 status ≠ CONCLUÍDO e teve ingestão
      🔴 publicou mas NÃO teve ingestão  (ou banco indisponível / site
         instável sem dado)
    'Teve ingestão' = há doc na camada bruta (raw) para a data.
    """
    jira_txt = str(jira or "SEM STATUS").strip()
    r = raw or 0
    n = norm or 0

    if not db_ok:
        return RED, "Falha ao consultar o banco — verificar manualmente"

    # Teve ingestão (raw>0): cor pelo status do Jira.
    if r > 0:
        extra = "" if n > 0 else "  (obs: raw>0 mas ainda não chegou à norm)"
        if _healthy(jira):
            return GREEN, "CONCLUÍDO e com ingestão no dia" + extra
        return YELLOW, f"Com ingestão no dia; status {jira_txt} (≠ Concluído)" + extra

    # Não teve ingestão (raw==0).
    if site == Status.SIM:
        return RED, f"Publicou, mas SEM ingestão no dia (Jira: {jira_txt})"
    if site == Status.ERRO:
        return RED, "Site instável e sem ingestão — verificar manualmente"
    # Portal não publicou → nada a ingerir → OK.
    return GREEN, "Portal sem edição no dia"


def _site_cell(site: Status) -> str:
    return {
        Status.SIM: "✅  Sim, publicou",
        Status.NAO: "⚪  Não publicou",
        Status.ERRO: "⚠  Erro ao checar",
    }.get(site, "—")


def _count_cell(n) -> str:
    if n is None:
        return "⚠️  erro"
    return f"✅  Sim ({n})" if n > 0 else "❌  Não"


def build_report(results, dates: List[dt.date], db, path: str,
                 generated_at: dt.datetime) -> str:
    """results: saída de runner.run(); db: NormasDB; uma aba por data."""
    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    for date in dates:
        ws = wb.create_sheet(title=date.strftime("%d-%m-%Y"))
        rows_by_cat = {cat: [] for cat in CAT_ORDER}

        for e in results:
            site, site_detail = e["checks"][date]
            # Consulta ao banco defensiva: se falhar, marca verificação manual.
            try:
                raw = db.count_raw(e["origem"], date)
                norm = db.count_norm(e["origem"], date)
                db_ok = True
            except Exception:
                raw = norm = None
                db_ok = False
            cat, diag = _classify(site, raw, norm, e.get("status_jira"), db_ok)
            if site == Status.ERRO and site_detail:
                diag += f"  [{site_detail}]"
            # Pedido da gestão: nas bases com inconsistência (🔴/🟡), mostrar
            # ao final quem está no card do Jira (assignee) para indagar direto.
            if cat in (RED, YELLOW):
                resp = str(e.get("assignee") or "").strip()
                diag += f"   · Resp.: {resp or 'sem responsável no Jira'}"
            try:
                ing = db.ingestion_ts(e["origem"], date) if db_ok else None
            except Exception:
                ing = None
            if ing:
                ing_txt = ing.strftime("%d/%m/%Y %H:%M")
            else:
                # Sem ingestão para a data checada (qualquer categoria).
                # Mostramos até que dia de EDIÇÃO temos dado no banco
                # (data_emissao) — e não quando o spider rodou por último —
                # para não contradizer o raw=Não. Útil também p/ bases que
                # publicam esporadicamente (AM, RR): mostra a última edição.
                try:
                    ult = db.last_emission(e["origem"])
                except Exception:
                    ult = None
                ing_txt = f"último dado: {ult.strftime('%d/%m/%Y')}" if ult else "sem dado no banco"
            rows_by_cat[cat].append({
                "cat": cat,
                "data": date.strftime("%d/%m/%Y"),
                "origem": f"{e['origem']}  ({e.get('bw') or '-'})",
                "site": _site_cell(site),
                "raw": _count_cell(raw),
                "norm": _count_cell(norm),
                "diag": diag,
                "ing": ing_txt,
            })

        for cat in rows_by_cat:
            rows_by_cat[cat].sort(key=lambda r: r["origem"])

        n = len(results)
        nr, ny, ng = (len(rows_by_cat[RED]), len(rows_by_cat[YELLOW]),
                      len(rows_by_cat[GREEN]))

        # Título + resumo
        ws.append([f"LEGALBOT — DQ Diários Oficiais  |  {date.strftime('%d/%m/%Y')}"])
        ws.append([f"{n} origens   ·   🔴 {nr} Sem ingestão   ·   "
                   f"🟡 {ny} ≠ Concluído   ·   🟢 {ng} OK   ·   "
                   f"Gerado {generated_at.strftime('%d/%m/%Y %H:%M')}"])
        ws.append([])
        ws.append(HEADERS)
        hdr_row = ws.max_row
        for c in range(1, len(HEADERS) + 1):
            cell = ws.cell(row=hdr_row, column=c)
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = HEADER_FILL
            cell.alignment = Alignment(horizontal="center", vertical="center",
                                       wrap_text=True)

        for cat in CAT_ORDER:
            rows = rows_by_cat[cat]
            ws.append([f"{CAT_LABEL[cat]}   —   {len(rows)} origem(ns)"])
            sec = ws.max_row
            ws.cell(row=sec, column=1).font = Font(bold=True)
            for c in range(1, len(HEADERS) + 1):
                ws.cell(row=sec, column=c).fill = SECTION_FILL
            for r in rows:
                ws.append([r["cat"], r["data"], r["origem"], r["site"],
                           r["raw"], r["norm"], r["diag"], r["ing"]])
                rr = ws.max_row
                ws.cell(row=rr, column=1).fill = CAT_FILL[cat]
                ws.cell(row=rr, column=1).alignment = Alignment(horizontal="center")

        # Larguras e freeze
        for col, w in zip("ABCDEFGH", [8, 12, 26, 20, 18, 20, 52, 18]):
            ws.column_dimensions[col].width = w
        ws.freeze_panes = "A5"
        ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=8)
        ws.cell(row=1, column=1).font = Font(bold=True, size=13)
        ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=8)

    import os
    os.makedirs(os.path.dirname(path), exist_ok=True)
    wb.save(path)
    return path
