"""Runner: lê a planilha de entrada, roda os spiders registrados e
compila um .xlsx de saída no mesmo formato (Sim/Não por data).

Uso:
    python -m src.diarios.runner                      # hoje e ontem
    python -m src.diarios.runner --dates 2026-07-21 2026-07-22
    python -m src.diarios.runner --only AC/DOE BA/DOE  # subconjunto
"""
from __future__ import annotations

import argparse
import datetime as dt
import os
from typing import List, Optional

import openpyxl
from openpyxl.styles import Alignment, Font, PatternFill

from .base import Status
from .registry import get_spider, load_all_spiders

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
INPUT_XLSX = os.path.join(ROOT, "PLANILHA", "links_does.xlsx")
OUTPUT_DIR = os.path.join(ROOT, "output")

# Colunas da planilha de entrada (1-indexed)
COL_BW, COL_ORIGEM, COL_STATUS, COL_URL = 1, 2, 3, 4


def read_planilha(path: str = INPUT_XLSX):
    """Retorna lista de dicts: {bw, origem, status_jira, url}."""
    wb = openpyxl.load_workbook(path, data_only=True)
    ws = wb["Planilha1"]
    rows = []
    for r in range(2, ws.max_row + 1):
        origem = ws.cell(row=r, column=COL_ORIGEM).value
        url = ws.cell(row=r, column=COL_URL).value
        if not origem or not url:
            continue
        rows.append({
            "bw": ws.cell(row=r, column=COL_BW).value,
            "origem": str(origem).strip(),
            "status_jira": ws.cell(row=r, column=COL_STATUS).value,
            "url": str(url).strip(),
        })
    return rows


def default_dates() -> List[dt.date]:
    """Ontem e hoje."""
    today = dt.date.today()
    return [today - dt.timedelta(days=1), today]


def run(dates: List[dt.date], only: Optional[List[str]] = None,
        use_db: bool = False):
    load_all_spiders()
    rows = read_planilha()
    if only:
        wanted = {o.strip().upper() for o in only}
        rows = [r for r in rows if r["origem"].upper() in wanted]

    db = None
    if use_db:
        from .db import NormasDB
        db = NormasDB()

    results = []
    for row in rows:
        spider_cls = get_spider(row["origem"])
        entry = {**row, "engine": "-", "checks": {}, "db": None}
        if spider_cls is None:
            entry["engine"] = "(não implementado)"
            for d in dates:
                entry["checks"][d] = (Status.NA, "")
            results.append(entry)
            print(f"  [ ] {row['origem']:<22} (spider não implementado)")
            continue

        spider = spider_cls(origem=row["origem"], url=row["url"])
        entry["engine"] = spider.engine
        checks = spider.check_dates(dates)
        for d in dates:
            cr = checks[d]
            entry["checks"][d] = (cr.status, cr.detail)
        summary = " ".join(
            f"{d.strftime('%d/%m')}={entry['checks'][d][0].value}" for d in dates
        )
        db_txt = ""
        if db is not None:
            r = db.lookup(row["origem"])
            entry["db"] = r
            db_txt = f"  banco={r.date.strftime('%d/%m/%Y') if r.date else '-'} ({r.collection or '-'})"
        print(f"  [x] {row['origem']:<22} [{spider.engine:<10}] {summary}{db_txt}")
        results.append(entry)

    if db is not None:
        db.close()
    return results, dates


# ---------------------------------------------------------------------- #
# Escrita do .xlsx de saída
# ---------------------------------------------------------------------- #
FILL = {
    Status.SIM: PatternFill("solid", fgColor="C6EFCE"),
    Status.NAO: PatternFill("solid", fgColor="FFC7CE"),
    Status.ERRO: PatternFill("solid", fgColor="FFEB9C"),
    Status.NA: PatternFill("solid", fgColor="F2F2F2"),
}
HEADER_FILL = PatternFill("solid", fgColor="4472C4")


def _defasagem(entry, dates):
    """Compara a data +recente confirmada no site (Sim) com a do banco.
    Retorna (texto, atrasado?)."""
    db = entry.get("db")
    if not db or not db.date:
        return ("", False)
    sim_dates = [d for d in dates if entry["checks"][d][0] == Status.SIM]
    if not sim_dates:
        return ("banco ok", False)
    site_latest = max(sim_dates)
    if db.date < site_latest:
        return (f"banco atrasado {(site_latest - db.date).days}d", True)
    return ("banco em dia", False)


def write_xlsx(results, dates: List[dt.date], path: str) -> str:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Verificacao"

    has_db = any(e.get("db") for e in results)
    headers = ["BW", "Origem", "Status Jira", "URL do portal", "Engine"]
    headers += [d.strftime("%d/%m/%Y") for d in dates]
    if has_db:
        headers += ["Banco (data)", "Collection", "Defasagem"]
    ws.append(headers)
    for c in range(1, len(headers) + 1):
        cell = ws.cell(row=1, column=c)
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = HEADER_FILL
        cell.alignment = Alignment(horizontal="center")

    for entry in results:
        base_cols = [
            entry["bw"], entry["origem"], entry["status_jira"],
            entry["url"], entry["engine"],
        ]
        row_vals = base_cols + [entry["checks"][d][0].value for d in dates]
        db = entry.get("db")
        if has_db:
            defas_txt, atrasado = _defasagem(entry, dates)
            row_vals += [
                db.date.strftime("%d/%m/%Y") if db and db.date else "-",
                (db.collection if db and db.collection else "-"),
                defas_txt,
            ]
        ws.append(row_vals)
        r = ws.max_row
        for i, d in enumerate(dates):
            status, detail = entry["checks"][d]
            cell = ws.cell(row=r, column=len(base_cols) + 1 + i)
            cell.fill = FILL[status]
            cell.alignment = Alignment(horizontal="center")
            if detail:
                cell.comment = openpyxl.comments.Comment(detail, "spider")
        if has_db:
            _, atrasado = _defasagem(entry, dates)
            defas_cell = ws.cell(row=r, column=len(base_cols) + len(dates) + 3)
            defas_cell.fill = FILL[Status.NAO] if atrasado else FILL[Status.SIM]
            defas_cell.alignment = Alignment(horizontal="center")

    widths = [10, 24, 22, 55, 12] + [13] * len(dates)
    if has_db:
        widths += [14, 12, 18]
    for i, w in enumerate(widths, start=1):
        ws.column_dimensions[openpyxl.utils.get_column_letter(i)].width = w
    ws.freeze_panes = "A2"

    os.makedirs(os.path.dirname(path), exist_ok=True)
    wb.save(path)
    return path


def main():
    ap = argparse.ArgumentParser(description="Verificador de diários oficiais")
    ap.add_argument("--dates", nargs="+", help="Datas YYYY-MM-DD (padrão: ontem e hoje)")
    ap.add_argument("--only", nargs="+", help="Verificar apenas estas origens")
    ap.add_argument("--db", action="store_true",
                    help="Também consultar o banco (data mais recente + collection)")
    ap.add_argument("--report", action="store_true",
                    help="Gera o relatório DQ rico (site x raw x norm x Jira), 1 aba por data")
    ap.add_argument("--no-jira", action="store_true",
                    help="No --report, não puxa status ao vivo do Jira (usa a coluna da planilha)")
    ap.add_argument("--out", help="Caminho do xlsx de saída")
    args = ap.parse_args()

    if args.dates:
        dates = [dt.datetime.strptime(x, "%Y-%m-%d").date() for x in args.dates]
    else:
        dates = default_dates()

    # Falha rápida: se o relatório/consulta ao banco vai precisar do Mongo,
    # valida a conexão ANTES de rodar ~1 min de checagens de site. Assim, se o
    # Twingate caiu, avisa de cara em vez de quebrar no fim.
    if args.report or args.db:
        try:
            from .db import NormasDB
            probe = NormasDB()
            probe.ping()
            probe.close()
        except Exception as exc:
            print("\n" + "=" * 60)
            print("⚠️  BANCO (Mongo) INDISPONÍVEL — provavelmente o Twingate caiu.")
            print("    Reconecte o Twingate e rode novamente.")
            print(f"    (detalhe: {type(exc).__name__})")
            print("=" * 60)
            raise SystemExit(2)

    print(f"Datas verificadas: {', '.join(d.strftime('%d/%m/%Y') for d in dates)}\n")
    # (o relatório rico faz suas próprias contagens no report.py)
    results, dates = run(dates, only=args.only, use_db=args.db)

    # Status ao vivo do Jira (fonte da verdade) — sobrepõe a coluna da planilha.
    # Também traz o responsável (assignee) para o diagnóstico das bases c/ inconsistência.
    if args.report and not args.no_jira:
        try:
            from .jira import Jira
            info = Jira().details([e["bw"] for e in results])
            diff = 0
            for e in results:
                d = info.get(str(e["bw"]).strip())
                if not d:
                    continue
                s = d.get("status")
                if s:
                    if s.strip().upper() != str(e.get("status_jira") or "").strip().upper():
                        diff += 1
                    e["status_jira"] = s
                e["assignee"] = d.get("assignee")
            print(f"\nJira: {len(info)} status sincronizados ao vivo "
                  f"({diff} diferentes da planilha).")
        except Exception as exc:
            print(f"\nJira indisponível ({type(exc).__name__}) — "
                  f"usando status da planilha.")

    stamp = dates[-1].strftime("%Y-%m-%d")
    if args.report:
        from .db import NormasDB
        from .report import build_report
        generated_at = dt.datetime.now()
        # Inclui hora no nome para guardar snapshots ao longo do dia
        # (o retrato muda conforme os spiders vão coletando).
        snap = generated_at.strftime("%Y-%m-%d_%Hh%M")
        db = NormasDB()
        out = args.out or os.path.join(OUTPUT_DIR, f"dq_report_{snap}.xlsx")
        path = build_report(results, dates, db, out, generated_at)
        db.close()
        print(f"\nRelatório DQ: {path}")
    else:
        out = args.out or os.path.join(OUTPUT_DIR, f"verificacao_diarios_{stamp}.xlsx")
        path = write_xlsx(results, dates, out)
        print(f"\nPlanilha de saída: {path}")


if __name__ == "__main__":
    main()
