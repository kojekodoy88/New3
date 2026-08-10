"""Local document exports for workforce leadership reporting."""

from io import BytesIO

import pandas as pd
from docx import Document
from pptx import Presentation
from pptx.util import Inches
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy import select
from sqlalchemy.orm import Session

from models.models import Employee
from services.analytics_service import age_on, retirement_date


def workforce_frame(session: Session, company: str | None = None) -> pd.DataFrame:
    query = select(Employee).where(Employee.is_archived.is_(False))
    if company:
        query = query.where(Employee.company == company)
    rows = []
    for employee in session.scalars(query.order_by(Employee.company, Employee.full_name)):
        rows.append({"Employee No.": employee.employee_code, "Company": employee.company, "Full name": employee.full_name, "Date of birth": employee.birth_date, "Place of birth": employee.birth_place, "Age": age_on(employee.birth_date), "Join date": employee.date_join, "Retirement date": retirement_date(employee), "Position": employee.current_position, "Section": employee.section, "Department": employee.department, "Division": employee.division, "Manager": employee.manager_employee_code, "Grade": employee.current_grade})
    return pd.DataFrame(rows)


def excel_export(frame: pd.DataFrame) -> bytes:
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        frame.to_excel(writer, sheet_name="Workforce Report", index=False)
    return output.getvalue()


def word_export(frame: pd.DataFrame, title: str) -> bytes:
    document = Document()
    document.add_heading(title, 0)
    document.add_paragraph("BATAM ASSET PEOPLE INTELLIGENCE PLATFORM · Local confidential report")
    table = document.add_table(rows=1, cols=len(frame.columns))
    for cell, column in zip(table.rows[0].cells, frame.columns):
        cell.text = str(column)
    for _, row in frame.head(50).fillna("—").iterrows():
        cells = table.add_row().cells
        for cell, value in zip(cells, row):
            cell.text = str(value)
    output = BytesIO()
    document.save(output)
    return output.getvalue()


def powerpoint_export(frame: pd.DataFrame, title: str) -> bytes:
    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[0])
    slide.shapes.title.text = title
    slide.placeholders[1].text = f"Total employee records: {len(frame):,}\nBATAM ASSET PEOPLE INTELLIGENCE PLATFORM"
    data_slide = presentation.slides.add_slide(presentation.slide_layouts[5])
    data_slide.shapes.title.text = "Workforce Snapshot"
    textbox = data_slide.shapes.add_textbox(Inches(0.7), Inches(1.4), Inches(8.5), Inches(4.8))
    textbox.text_frame.text = frame.head(12).fillna("—").to_string(index=False)
    output = BytesIO()
    presentation.save(output)
    return output.getvalue()


def pdf_export(frame: pd.DataFrame, title: str) -> bytes:
    output = BytesIO()
    styles = getSampleStyleSheet()
    story = [Paragraph(title, styles["Title"]), Spacer(1, 12), Paragraph("BATAM ASSET PEOPLE INTELLIGENCE PLATFORM · Local confidential report", styles["Normal"])]
    values = [list(frame.columns)] + frame.head(35).fillna("—").astype(str).values.tolist()
    table = Table(values, repeatRows=1)
    table.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#006FE6")), ("TEXTCOLOR", (0, 0), (-1, 0), colors.white), ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#DCE8F4")), ("FONTSIZE", (0, 0), (-1, -1), 6)]))
    story.append(table)
    SimpleDocTemplate(output, pagesize=A4).build(story)
    return output.getvalue()