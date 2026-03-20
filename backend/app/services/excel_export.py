import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import os
from datetime import datetime
from pathlib import Path

# ✅ Absolute path so exports always land in the right place
#    regardless of where uvicorn is launched from
EXPORTS_DIR = Path(__file__).resolve().parent.parent / "exports"
EXPORTS_DIR.mkdir(parents=True, exist_ok=True)


def export_recipients_to_excel(campaign_name: str, recipients: list) -> str:
    """
    Create a formatted Excel sheet of recipients for the given campaign.
    Returns the file path.
    """

    # ✅ Guard: nothing to export
    if not recipients:
        raise ValueError("[ExcelExporter] No recipients provided — nothing to export.")

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Recipients"

    # --- Styles ---
    header_fill = PatternFill(start_color="4F46E5", end_color="4F46E5", fill_type="solid")
    header_font = Font(bold=True, color="FFFFFF", size=11)
    border = Border(
        left=Side(style="thin", color="D1D5DB"),
        right=Side(style="thin", color="D1D5DB"),
        top=Side(style="thin", color="D1D5DB"),
        bottom=Side(style="thin", color="D1D5DB"),
    )

    # Campaign info rows
    ws["A1"] = "Campaign:"
    ws["B1"] = campaign_name
    ws["A1"].font = Font(bold=True)
    ws["A2"] = "Exported At:"
    ws["B2"] = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    ws["A2"].font = Font(bold=True)
    ws["A3"] = "Total Recipients:"
    ws["B3"] = len(recipients)
    ws["A3"].font = Font(bold=True)

    # Blank row before table
    ws.append([])

    # Headers
    headers = ["#", "Name", "Email", "Status", "Sent At"]
    ws.append(headers)
    header_row = ws.max_row

    for col_idx, header in enumerate(headers, 1):
        cell = ws.cell(row=header_row, column=col_idx)
        cell.font = header_font
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center")
        cell.border = border

    # Data rows
    alt_fill = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")

    for i, r in enumerate(recipients, 1):
        # ✅ Use real status and sent_at from recipient data if available
        status = r.get("status", "Sent")
        sent_at = r.get("sent_at") or datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
        if isinstance(sent_at, datetime):
            sent_at = sent_at.strftime("%Y-%m-%d %H:%M UTC")

        row_data = [i, r.get("name", ""), r.get("email", ""), status, sent_at]
        ws.append(row_data)
        row_num = ws.max_row
        fill = alt_fill if i % 2 == 0 else None

        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_num, column=col_idx)
            cell.border = border
            if fill:
                cell.fill = fill
            cell.alignment = Alignment(horizontal="left")

    # Column widths
    col_widths = [5, 25, 35, 12, 22]
    for i, width in enumerate(col_widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = width

    # ✅ Save with error handling
    try:
        safe_name = "".join(c if c.isalnum() or c in " _-" else "_" for c in campaign_name)
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        filename = EXPORTS_DIR / f"{safe_name}_{timestamp}.xlsx"
        wb.save(filename)
        print(f"[ExcelExporter] Saved: {filename}")
        return str(filename)
    except Exception as e:
        raise RuntimeError(f"[ExcelExporter] Failed to save file: {e}")