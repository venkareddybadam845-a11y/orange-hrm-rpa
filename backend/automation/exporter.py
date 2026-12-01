"""Write the extracted employee table to CSV and Excel."""
import csv

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill

import config

HEADERS = ["Employee Id", "First (& Middle) Name", "Last Name", "Job Title", "Employment Status", "Sub Unit", "Supervisor"]
KEYS = ["emp_id", "first_name", "last_name", "job_title", "status", "sub_unit", "supervisor"]


def export(run_id: str, rows: list[dict]) -> dict:
    csv_path = config.EXPORT_DIR / f"employees_{run_id}.csv"
    xlsx_path = config.EXPORT_DIR / f"employees_{run_id}.xlsx"

    with open(csv_path, "w", newline="", encoding="utf-8-sig") as fh:
        writer = csv.writer(fh)
        writer.writerow(HEADERS)
        for r in rows:
            writer.writerow([r.get(k, "") for k in KEYS])

    wb = Workbook()
    ws = wb.active
    ws.title = "Employees"
    ws.append(HEADERS)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor="F97316")
        c.alignment = Alignment(horizontal="center")
    for r in rows:
        ws.append([r.get(k, "") for k in KEYS])
    for col in ws.columns:
        ws.column_dimensions[col[0].column_letter].width = max(len(str(c.value or "")) for c in col) + 4
    wb.save(xlsx_path)
    return {"csv": csv_path.name, "xlsx": xlsx_path.name}
