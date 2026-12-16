from io import BytesIO

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from xml.sax.saxutils import escape


MONEY_FORMAT = '"R$" #,##0.00;[Red]-"R$" #,##0.00'
HEADER_FILL = PatternFill("solid", fgColor="0F766E")
HEADER_FONT = Font(bold=True, color="FFFFFF")


# ---------------------------------------------------------------------------
# Utilitários
# ---------------------------------------------------------------------------
def safe_text(value):
    """Neutraliza injeção de fórmula em planilhas (=, +, -, @ no início)."""
    text = str(value)
    if text and text[0] in ("=", "+", "-", "@"):
        return "'" + text
    return text


def brl(value):
    """Formata 1234.5 como 'R$ 1.234,50'."""
    formatted = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {formatted}"


def pct(value):
    return "—" if value is None else f"{value:.1f}%".replace(".", ",")


def tx_label(t):
    return "Receita" if t.type == "income" else "Despesa"


# ---------------------------------------------------------------------------
# Excel
# ---------------------------------------------------------------------------
def _write_sheet(ws, headers, rows, money_cols=(), pct_cols=()):
    ws.append(headers)
    for cell in ws[1]:
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center")
    for row in rows:
        ws.append(row)
    for col in money_cols:
        for cell in ws[get_column_letter(col)][1:]:
            cell.number_format = MONEY_FORMAT
    for col in pct_cols:
        for cell in ws[get_column_letter(col)][1:]:
            cell.number_format = "0.0"
    for idx, _ in enumerate(headers, start=1):
        letter = get_column_letter(idx)
        longest = max((len(str(c.value)) for c in ws[letter] if c.value is not None), default=10)
        ws.column_dimensions[letter].width = min(max(longest + 2, 12), 50)
    ws.freeze_panes = "A2"


def build_xlsx(report, wallet):
    wb = Workbook()

    ws = wb.active
    ws.title = "Resumo"
    a = report["analysis"]
    c, p = report["current"], report["previous"]
    top = a["top_category"]
    summary_rows = [
        ["Período", f"{report['start']:%d/%m/%Y} a {report['end']:%d/%m/%Y}"],
        ["Carteira", wallet.name if wallet else "Todas"],
        ["Receitas", float(c["income"])],
        ["Despesas", float(c["expense"])],
        ["Resultado", float(c["balance"])],
        ["Resultado do período anterior", float(p["balance"])],
        ["Maior categoria de despesa", safe_text(top["name"]) if top else "—"],
        ["Renda comprometida (%)", float(a["committed_pct"]) if a["committed_pct"] is not None else "—"],
        ["Taxa de economia (%)", float(a["savings_rate"]) if a["savings_rate"] is not None else "—"],
        ["Gasto médio por dia", float(a["daily_expense"])],
    ]
    _write_sheet(ws, ["Indicador", "Valor"], summary_rows)
    for row in (3, 4, 5, 6, 11):
        ws.cell(row=row, column=2).number_format = MONEY_FORMAT

    _write_sheet(
        wb.create_sheet("Despesas por categoria"),
        ["Categoria", "Total", "% das despesas", "Qtde"],
        [[safe_text(r["name"]), float(r["total"]), float(r["pct"]), r["count"]] for r in report["expense_categories"]],
        money_cols=(2,),
        pct_cols=(3,),
    )
    _write_sheet(
        wb.create_sheet("Receitas por categoria"),
        ["Categoria", "Total", "% das receitas", "Qtde"],
        [[safe_text(r["name"]), float(r["total"]), float(r["pct"]), r["count"]] for r in report["income_categories"]],
        money_cols=(2,),
        pct_cols=(3,),
    )
    _write_sheet(
        wb.create_sheet("Carteiras"),
        ["Carteira", "Receitas", "Despesas", "Resultado", "Transações"],
        [
            [safe_text(w["name"]), float(w["income"]), float(w["expense"]), float(w["result"]), w["count"]]
            for w in report["wallet_rows"]
        ],
        money_cols=(2, 3, 4),
    )
    _write_sheet(
        wb.create_sheet("Comparação mensal"),
        ["Mês", "Receitas", "Despesas", "Resultado", "Var. despesas (%)"],
        [
            [
                m["label"],
                float(m["income"]),
                float(m["expense"]),
                float(m["result"]),
                float(m["expense_change"]) if m["expense_change"] is not None else "—",
            ]
            for m in report["monthly_rows"]
        ],
        money_cols=(2, 3, 4),
        pct_cols=(5,),
    )
    _write_sheet(
        wb.create_sheet("Histórico"),
        ["Data", "Descrição", "Tipo", "Categoria", "Carteira", "Valor"],
        [
            [
                t.date,
                safe_text(t.description),
                tx_label(t),
                safe_text(t.category.name),
                safe_text(t.wallet.name),
                float(t.amount) if t.type == "income" else -float(t.amount),
            ]
            for t in report["history"]
        ],
        money_cols=(6,),
    )
    for cell in wb["Histórico"]["A"][1:]:
        cell.number_format = "DD/MM/YYYY"

    buffer = BytesIO()
    wb.save(buffer)
    return buffer.getvalue()


# ---------------------------------------------------------------------------
# PDF
# ---------------------------------------------------------------------------
def _table(data, col_widths=None, right_cols=()):
    table = Table(data, colWidths=col_widths, repeatRows=1)
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0F766E")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F4F6FA")]),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#E3E8EF")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]
    for col in right_cols:
        style.append(("ALIGN", (col, 0), (col, -1), "RIGHT"))
    table.setStyle(TableStyle(style))
    return table


def build_pdf(report, wallet, user):
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
        title="Relatório FinanceFlow",
    )
    styles = getSampleStyleSheet()
    title = ParagraphStyle("T", parent=styles["Title"], textColor=colors.HexColor("#0F766E"))
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], spaceBefore=14, spaceAfter=6)
    cell = ParagraphStyle("C", parent=styles["BodyText"], fontSize=8, leading=10)

    c, a = report["current"], report["analysis"]
    top = a["top_category"]
    story = [
        Paragraph("FinanceFlow · Relatório financeiro", title),
        Paragraph(
            f"Período: {report['start']:%d/%m/%Y} a {report['end']:%d/%m/%Y} · "
            f"Carteira: {escape(wallet.name) if wallet else 'Todas'}",
            styles["BodyText"],
        ),
        Spacer(1, 10),
        Paragraph("Resumo", h2),
        _table(
            [
                ["Indicador", "Valor"],
                ["Receitas", brl(c["income"])],
                ["Despesas", brl(c["expense"])],
                ["Resultado", brl(c["balance"])],
                ["Resultado do período anterior", brl(report["previous"]["balance"])],
                ["Maior categoria de despesa", f"{top['name']} ({brl(top['total'])})" if top else "—"],
                ["Renda comprometida", pct(a["committed_pct"])],
                ["Taxa de economia", pct(a["savings_rate"])],
                ["Gasto médio por dia", brl(a["daily_expense"])],
            ],
            col_widths=[7 * cm, 10 * cm],
            right_cols=(1,),
        ),
    ]

    def category_section(heading, rows):
        story.append(Paragraph(heading, h2))
        if rows:
            story.append(
                _table(
                    [["Categoria", "Total", "%", "Qtde"]]
                    + [[Paragraph(escape(r["name"]), cell), brl(r["total"]), pct(r["pct"]), r["count"]] for r in rows],
                    col_widths=[8 * cm, 4 * cm, 2.5 * cm, 2.5 * cm],
                    right_cols=(1, 2, 3),
                )
            )
        else:
            story.append(Paragraph("Sem dados no período.", styles["BodyText"]))

    category_section("Despesas por categoria", report["expense_categories"])
    category_section("Receitas por categoria", report["income_categories"])

    story.append(Paragraph("Movimentações por carteira", h2))
    if report["wallet_rows"]:
        story.append(
            _table(
                [["Carteira", "Receitas", "Despesas", "Resultado", "Qtde"]]
                + [
                    [Paragraph(escape(w["name"]), cell), brl(w["income"]), brl(w["expense"]), brl(w["result"]), w["count"]]
                    for w in report["wallet_rows"]
                ],
                col_widths=[5 * cm, 3.5 * cm, 3.5 * cm, 3.5 * cm, 2 * cm],
                right_cols=(1, 2, 3, 4),
            )
        )
    else:
        story.append(Paragraph("Sem movimentações no período.", styles["BodyText"]))

    story.append(Paragraph("Comparação mensal", h2))
    story.append(
        _table(
            [["Mês", "Receitas", "Despesas", "Resultado", "Var. despesas"]]
            + [
                [m["label"], brl(m["income"]), brl(m["expense"]), brl(m["result"]), pct(m["expense_change"])]
                for m in report["monthly_rows"]
            ],
            col_widths=[3 * cm, 3.7 * cm, 3.7 * cm, 3.7 * cm, 3 * cm],
            right_cols=(1, 2, 3, 4),
        )
    )

    story.append(Paragraph(f"Histórico ({len(report['history'])} transações)", h2))
    if report["history"]:
        story.append(
            _table(
                [["Data", "Descrição", "Categoria", "Carteira", "Valor"]]
                + [
                    [
                        f"{t.date:%d/%m/%Y}",
                        Paragraph(escape(t.description), cell),
                        Paragraph(escape(t.category.name), cell),
                        Paragraph(escape(t.wallet.name), cell),
                        ("+ " if t.type == "income" else "- ") + brl(t.amount),
                    ]
                    for t in report["history"]
                ],
                col_widths=[2.2 * cm, 6 * cm, 3.5 * cm, 3 * cm, 3.3 * cm],
                right_cols=(4,),
            )
        )
    else:
        story.append(Paragraph("Nenhuma transação no período.", styles["BodyText"]))

    def footer(canvas, document):
        canvas.saveState()
        canvas.setFont("Helvetica", 7)
        canvas.setFillColor(colors.grey)
        canvas.drawString(1.5 * cm, 0.9 * cm, f"FinanceFlow · {user.email}")
        canvas.drawRightString(A4[0] - 1.5 * cm, 0.9 * cm, f"Página {document.page}")
        canvas.restoreState()

    doc.build(story, onFirstPage=footer, onLaterPages=footer)
    return buffer.getvalue()