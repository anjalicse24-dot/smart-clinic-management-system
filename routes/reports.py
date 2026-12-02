"""Module 9: administrative reports (print from the browser or Ctrl+P > Save as PDF)."""
from datetime import date
from flask import Blueprint, render_template, request
from db import fetch_all
from auth_utils import role_required

reports_bp = Blueprint("reports", __name__, url_prefix="/reports")

@reports_bp.route("/")
@role_required("Administrator")
def index():
    day = request.args.get("date") or date.today().isoformat()
    daily = fetch_all("SELECT a.appointment_time, a.status, a.reason, p.full_name AS patient, d.full_name AS doctor FROM appointments a "
                      "JOIN patients p ON a.patient_id=p.patient_id JOIN doctors d ON a.doctor_id=d.doctor_id "
                      "WHERE a.appointment_date=%s ORDER BY a.appointment_time", (day,))
    reg = fetch_all("SELECT DATE(created_at) AS day, COUNT(*) AS c FROM patients GROUP BY DATE(created_at) ORDER BY day DESC LIMIT 7")
    by_doc = fetch_all("SELECT d.full_name, COUNT(a.appointment_id) AS total, COALESCE(SUM(a.status='Completed'),0) AS done, "
                       "COALESCE(SUM(a.status IN ('Scheduled','Confirmed')),0) AS pending FROM doctors d "
                       "LEFT JOIN appointments a ON a.doctor_id=d.doctor_id GROUP BY d.doctor_id, d.full_name")
    bills = fetch_all("SELECT payment_status, COUNT(*) AS c, SUM(total_amount) AS total, SUM(amount_paid) AS paid FROM bills GROUP BY payment_status")
    return render_template("reports/index.html", day=day, daily=daily, reg=reg, by_doc=by_doc, bills=bills)
