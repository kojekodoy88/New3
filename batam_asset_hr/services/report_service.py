"""Standalone printable HTML report packs generated from local records."""

from __future__ import annotations

import base64
from datetime import date
from html import escape
from io import BytesIO

import pandas as pd
from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from models.models import Employee
from services.analytics_service import age_on, competency_gaps, dashboard_metrics, days_to_retirement, pa_trend
from services.photo_service import photo_file


def _table(frame: pd.DataFrame, empty_text: str) -> str:
    if frame.empty:
        return f'<p class="empty">{escape(empty_text)}</p>'
    return frame.fillna("—").to_html(index=False, border=0, classes="report-table", escape=True)


def _document(title: str, subtitle: str, content: str) -> str:
    generated = date.today().strftime("%d %B %Y")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>{escape(title)}</title>
<style>
@page {{ size: A4; margin: 16mm; }}
body {{ font-family: Arial, sans-serif; color: #14213D; line-height: 1.45; margin: 0; }}
.masthead {{ border-bottom: 4px solid #006FE6; padding-bottom: 15px; margin-bottom: 22px; }}
.kicker {{ color: #F78B1F; font-size: 10px; font-weight: 700; letter-spacing: 1.5px; }}
h1 {{ color: #003F80; font-size: 25px; margin: 5px 0; }} h2 {{ color: #003F80; font-size: 15px; margin: 26px 0 9px; }}
.subtitle, .meta {{ color: #52657C; font-size: 12px; margin: 0; }}
.metrics {{ display: table; width: 100%; border-spacing: 9px 0; margin: 18px -9px; }}
.metric {{ display: table-cell; background: #F3F7FC; border-top: 3px solid #006FE6; padding: 12px; width: 33%; }}
.metric.orange {{ border-top-color: #F78B1F; }} .metric-label {{ font-size: 10px; font-weight: 700; color: #52657C; text-transform: uppercase; }} .metric-value {{ color: #003F80; font-size: 24px; font-weight: 700; }}
.report-table {{ border-collapse: collapse; width: 100%; font-size: 10px; }} .report-table th {{ background: #006FE6; color: white; text-align: left; padding: 7px; }} .report-table td {{ border-bottom: 1px solid #DCE8F4; padding: 7px; vertical-align: top; }}
.profile {{ display: flex; gap: 20px; align-items: flex-start; }} .photo {{ width: 115px; height: 115px; object-fit: cover; border: 1px solid #DCE8F4; }} .details {{ flex: 1; }} .empty {{ color: #64748B; font-style: italic; }}
.footer {{ border-top: 1px solid #DCE8F4; color: #64748B; font-size: 9px; margin-top: 30px; padding-top: 8px; }}
@media print {{ .no-print {{ display: none; }} body {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }} }}
</style></head><body>
<button class="no-print" onclick="window.print()" style="margin:0 0 12px;background:#F78B1F;color:white;border:0;padding:9px 14px;font-weight:bold;cursor:pointer;">Print this report</button>
<header class="masthead"><div class="kicker">BATAM ASSET HR · CONFIDENTIAL LOCAL REPORT</div><h1>{escape(title)}</h1><p class="subtitle">{escape(subtitle)}</p><p class="meta">Generated locally on {generated}</p></header>
{content}<footer class="footer">BATAM ASSET HR Intelligence System · MEB · ELB · DEB · Local confidential document</footer></body></html>"""


def _metric(label: str, value: int, orange: bool = False) -> str:
    accent = " orange" if orange else ""
    return f'<div class="metric{accent}"><div class="metric-label">{escape(label)}</div><div class="metric-value">{value:,}</div></div>'


def group_report(session: Session, company: str | None) -> str:
    scope = company or "BATAM Group"
    metrics = dashboard_metrics(session, company)
    query = select(Employee).where(Employee.is_archived.is_(False))
    if company:
        query = query.where(Employee.company == company)
    employees = list(session.scalars(query.order_by(Employee.company, Employee.full_name)))
    retirement_rows = []
    for employee in employees:
        countdown = days_to_retirement(employee)
        if countdown is not None and 0 <= countdown <= 1095:
            retirement_rows.append({"Employee": employee.full_name, "Company": employee.company, "Position": employee.current_position or "—", "Days to retirement": countdown, "Critical role": "Yes" if employee.critical_position else "No"})
    trend = pa_trend(session, company)
    gaps = competency_gaps(session, company)
    content = f"""
<section class="metrics">{_metric('Total employees', metrics['total_employees'])}{_metric('Critical positions', metrics['critical_positions'], True)}{_metric('Retirements within 1 year', metrics['retiring_soon'], True)}</section>
<h2>Five-year performance appraisal trend</h2>{_table(trend, 'No performance appraisal records are available.')}
<h2>Competency gap overview</h2>{_table(gaps, 'No competency gaps have been identified.')}
<h2>Retirement horizon · next 3 years</h2>{_table(pd.DataFrame(retirement_rows), 'No employee retirements fall within the next three years.')}
"""
    return _document(f"{scope} Workforce Intelligence Pack", "Leadership review of workforce health, continuity risk, and capability priorities.", content)


def _photo_html(employee: Employee) -> str:
    stored_photo = photo_file(employee)
    if not stored_photo:
        return ""
    with Image.open(stored_photo) as image:
        thumbnail = image.convert("RGB")
        thumbnail.thumbnail((320, 320))
        output = BytesIO()
        thumbnail.save(output, format="JPEG", quality=78, optimize=True)
    encoded = base64.b64encode(output.getvalue()).decode("ascii")
    return f'<img class="photo" alt="Employee photo" src="data:image/jpeg;base64,{encoded}">'


def employee_report(employee: Employee) -> str:
    career = pd.DataFrame([{"Position": item.position, "Grade": item.grade, "Department": item.department, "Start date": item.start_date, "End date": item.end_date} for item in employee.career_history])
    appraisal = pd.DataFrame([{"Year": item.appraisal_year, "Score": item.score, "Rating": item.rating} for item in sorted(employee.appraisals, key=lambda item: item.appraisal_year, reverse=True)])
    competencies = pd.DataFrame([{"Competency": item.competency_name, "Current level": item.current_level, "Required level": item.required_level, "Certification": item.certification, "Expiry": item.expiry_date} for item in employee.competencies])
    retirement = days_to_retirement(employee)
    overview = pd.DataFrame([{"Employee code": employee.employee_code, "Company": employee.company, "Current position": employee.current_position or "—", "Grade": employee.current_grade or "—", "Age": age_on(employee.birth_date) or "—", "Retirement countdown": f"{retirement:,} days" if retirement is not None else "—"}])
    content = f"""
<section class="profile">{_photo_html(employee)}<div class="details"><h2>Employee summary</h2>{_table(overview, 'No employee summary is available.')}</div></section>
<h2>Career history</h2>{_table(career, 'No career history records are available.')}
<h2>Performance appraisals</h2>{_table(appraisal, 'No performance appraisal records are available.')}
<h2>Competency matrix & certifications</h2>{_table(competencies, 'No competency records are available.')}
"""
    return _document(f"Employee 360 · {employee.full_name}", f"Individual leadership review · {employee.employee_code} · {employee.company}", content)
