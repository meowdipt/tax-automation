from datetime import date
from decimal import Decimal
from pathlib import Path
import logging
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph
from reportlab.lib.styles import getSampleStyleSheet
from .config import settings

logger = logging.getLogger("tax_reports")

def create_reports_dir():
    reports_dir = settings.reports_path
    reports_dir.mkdir(parents=True, exist_ok=True)
    return reports_dir

def save_excel_report(period: tuple[date, date], balance_df: pd.DataFrame, pnl_df: pd.DataFrame,
                      vat: dict, profit_tax: dict, ndfl: dict) -> str:
    reports_dir = create_reports_dir()
    fname = reports_dir / f"reports_{period[0]}_{period[1]}.xlsx"
    
    wb = Workbook()
    ws = wb.active
    ws.title = "Баланс"
    ws.append(["Счёт", "Наименование", "Тип", "Сальдо"])
    for _, row in balance_df.iterrows():
        ws.append([row["account_code"], row["account_name"], row["type"], float(row["balance"])])
    
    ws2 = wb.create_sheet("ОФР")
    ws2.append(["Счёт", "Наименование", "Тип", "Сумма"])
    for _, row in pnl_df.iterrows():
        ws2.append([row["account_code"], row["account_name"], row["type"], float(row["amount"])])
    
    ws3 = wb.create_sheet("НДС")
    ws3.append(["Вид", "Ставка", "Сумма НДС"])
    for item in vat["by_rate"]:
        ws3.append([item["kind"], float(item["rate"]), float(item["vat"])])
    ws3.append([])
    ws3.append(["Выходной НДС", "", float(vat["output_vat"])])
    ws3.append(["Входной НДС", "", float(vat["input_vat"])])
    ws3.append(["НДС к уплате", "", float(vat["vat_payable"])])
    
    ws4 = wb.create_sheet("Налог на прибыль")
    ws4.append(["Прибыль до налогообложения", float(profit_tax["profit_before_tax"])])
    ws4.append(["Ставка", float(profit_tax["rate"])])
    ws4.append(["Начислено налога", float(profit_tax["tax_accrued"])])
    
    ws5 = wb.create_sheet("НДФЛ")
    ws5.append(["Совокупный доход", float(ndfl["gross_income"])])
    ws5.append(["Ставка", float(ndfl["rate"])])
    ws5.append(["Начислено НДФЛ", float(ndfl["ndfl_accrued"])])
    ws5.append(["Удержано", float(ndfl["ndfl_withheld"])])
    ws5.append(["К уплате", float(ndfl["ndfl_payable"])])
    
    wb.save(str(fname))
    return str(fname)

def save_pdf_summary(period: tuple[date, date], vat: dict, profit_tax: dict, ndfl: dict) -> str:
    reports_dir = create_reports_dir()
    fname = reports_dir / f"summary_{period[0]}_{period[1]}.pdf"
    
    doc = SimpleDocTemplate(str(fname), pagesize=A4)
    elements = []
    styles = getSampleStyleSheet()
    
    title = Paragraph(f"Налоговый отчет за период: {period[0]} - {period[1]}", styles['Title'])
    elements.append(title)
    elements.append(Paragraph("<br/><br/>", styles['Normal']))
    
    tax_data = [
        ["Налог", "Сумма"],
        ["НДС к уплате", f"{vat['vat_payable']:.2f} ₽"],
        ["Налог на прибыль", f"{profit_tax['tax_accrued']:.2f} ₽"],
        ["НДФЛ к уплате", f"{ndfl['ndfl_payable']:.2f} ₽"]
    ]
    
    tax_table = Table(tax_data, colWidths=[200, 100])
    tax_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    elements.append(tax_table)
    elements.append(Paragraph("<br/><br/>", styles['Normal']))
    
    vat_title = Paragraph("Детализация НДС:", styles['Heading2'])
    elements.append(vat_title)
    
    vat_data = [["Вид", "Ставка", "Сумма НДС"]]
    for item in vat["by_rate"]:
        vat_data.append([item["kind"], f"{item['rate']*100:.1f}%", f"{item['vat']:.2f} ₽"])
    
    vat_table = Table(vat_data, colWidths=[100, 100, 100])
    vat_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.lightgrey),
        ('GRID', (0, 0), (-1, -1), 1, colors.black),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER')
    ]))
    elements.append(vat_table)
    
    doc.build(elements)
    return str(fname)