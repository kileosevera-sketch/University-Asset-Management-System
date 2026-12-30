import csv
import io
from datetime import datetime
from typing import Any, List, Optional
from fastapi import HTTPException

try:
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False

try:
    import openpyxl
    from openpyxl.styles import Alignment, Font, PatternFill

    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False


def generate_csv_bytes(
    title: str,
    headers: List[str],
    rows: List[List[Any]],
    summary_line: Optional[str] = None,
) -> bytes:
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow([title])
    writer.writerow([f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"])
    if summary_line:
        writer.writerow([summary_line])
    writer.writerow([])
    writer.writerow(headers)
    for row in rows:
        writer.writerow(row)
    return buf.getvalue().encode("utf-8-sig")


def generate_excel_bytes(
    title: str,
    headers: List[str],
    rows: List[List[Any]],
    totals_row: Optional[List[Any]] = None,
) -> bytes:
    if not OPENPYXL_AVAILABLE:
        raise HTTPException(
            status_code=501,
            detail="Excel export requires 'openpyxl'. Install it with: pip install openpyxl",
        )

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Report"

    dark_brown = PatternFill(start_color="4B2E23", end_color="4B2E23", fill_type="solid")
    gold_fill = PatternFill(start_color="F5EFE6", end_color="F5EFE6", fill_type="solid")
    total_fill = PatternFill(start_color="D7B98E", end_color="D7B98E", fill_type="solid")

    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=max(1, len(headers)))
    title_cell = ws.cell(row=1, column=1, value=title)
    title_cell.font = Font(name="Calibri", size=14, bold=True, color="FFFFFF")
    title_cell.fill = dark_brown
    title_cell.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[1].height = 28

    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=max(1, len(headers)))
    meta_cell = ws.cell(
        row=2,
        column=1,
        value=f"University Asset Management System | Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
    )
    meta_cell.font = Font(name="Calibri", size=10, italic=True, color="30251E")
    meta_cell.fill = gold_fill

    header_row_idx = 4
    for col_idx, h in enumerate(headers, start=1):
        cell = ws.cell(row=header_row_idx, column=col_idx, value=h)
        cell.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        cell.fill = dark_brown
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for r_idx, row in enumerate(rows, start=header_row_idx + 1):
        for c_idx, val in enumerate(row, start=1):
            ws.cell(row=r_idx, column=c_idx, value=val)

    if totals_row:
        t_idx = header_row_idx + len(rows) + 1
        for c_idx, val in enumerate(totals_row, start=1):
            cell = ws.cell(row=t_idx, column=c_idx, value=val)
            cell.font = Font(name="Calibri", size=10, bold=True, color="30251E")
            cell.fill = total_fill

    for col in ws.columns:
        max_len = 12
        col_letter = openpyxl.utils.get_column_letter(col[0].column)
        for cell in col:
            if cell.value is not None:
                max_len = max(max_len, min(42, len(str(cell.value)) + 3))
        ws.column_dimensions[col_letter].width = max_len

    out = io.BytesIO()
    wb.save(out)
    out.seek(0)
    return out.getvalue()


def generate_pdf_bytes(
    title: str,
    headers: List[str],
    rows: List[List[Any]],
    summary_text: Optional[str] = None,
    totals_row: Optional[List[Any]] = None,
) -> bytes:
    if not REPORTLAB_AVAILABLE:
        raise HTTPException(
            status_code=501,
            detail="PDF export requires 'reportlab'. Install it with: pip install reportlab",
        )

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=landscape(A4),
        leftMargin=0.4 * inch,
        rightMargin=0.4 * inch,
        topMargin=0.45 * inch,
        bottomMargin=0.45 * inch,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Heading1"],
        fontSize=15,
        textColor=colors.HexColor("#4B2E23"),
        spaceAfter=4,
    )
    meta_style = ParagraphStyle(
        "ReportMeta",
        parent=styles["Normal"],
        fontSize=9,
        textColor=colors.HexColor("#82766B"),
        spaceAfter=10,
    )
    cell_style = ParagraphStyle(
        "Cell", parent=styles["Normal"], fontSize=7.5, leading=9.5
    )

    elements = [
        Paragraph(title, title_style),
        Paragraph(
            f"University Asset Management System &bull; Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            meta_style,
        ),
    ]
    if summary_text:
        elements.append(Paragraph(summary_text, meta_style))
    elements.append(Spacer(1, 6))

    table_data = [[Paragraph(f"<b>{h}</b>", ParagraphStyle("Hdr", parent=cell_style, textColor=colors.white)) for h in headers]]
    for row in rows:
        table_data.append([Paragraph(str(val if val is not None else ""), cell_style) for val in row])
    if totals_row:
        table_data.append([Paragraph(f"<b>{val}</b>", cell_style) for val in totals_row])

    page_w = landscape(A4)[0] - 0.8 * inch
    col_w = page_w / max(1, len(headers))
    tbl = Table(table_data, colWidths=[col_w] * len(headers), repeatRows=1)

    style_cmds = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4B2E23")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("ALIGN", (0, 0), (-1, 0), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#D7B98E")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F5EFE6")]),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]
    if totals_row:
        style_cmds.append(
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#D7B98E"))
        )
    tbl.setStyle(TableStyle(style_cmds))
    elements.append(tbl)
    doc.build(elements)
    buf.seek(0)
    return buf.getvalue()
