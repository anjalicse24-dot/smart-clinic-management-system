"""Module 7: list and print prescriptions."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from db import fetch_all, fetch_one
from auth_utils import role_required

prescriptions_bp = Blueprint("prescriptions", __name__, url_prefix="/prescriptions")

@prescriptions_bp.route("/")
@role_required("Administrator", "Doctor")
def index():
    q = request.args.get("q", "").strip()
    sql = ("SELECT rx.prescription_id, rx.created_at, v.visit_id, p.full_name AS patient, p.patient_code, d.full_name AS doctor, "
           "(SELECT GROUP_CONCAT(medicine_name SEPARATOR ', ') FROM prescription_items i WHERE i.prescription_id=rx.prescription_id) AS medicines "
           "FROM prescriptions rx JOIN visits v ON rx.visit_id=v.visit_id JOIN patients p ON v.patient_id=p.patient_id "
           "JOIN doctors d ON v.doctor_id=d.doctor_id WHERE (p.full_name LIKE %s OR p.patient_code LIKE %s)")
    params = [f"%{q}%"] * 2
    if session.get("doctor_id"): sql += " AND v.doctor_id=%s"; params.append(session["doctor_id"])
    return render_template("prescriptions/list.html", rows=fetch_all(sql + " ORDER BY rx.prescription_id DESC", tuple(params)), q=q)

@prescriptions_bp.route("/<int:rid>/print")
@role_required("Administrator", "Doctor")
def print_rx(rid):
    rx = fetch_one("SELECT rx.*, v.visit_date, p.full_name AS patient, p.patient_code, p.age, p.gender, d.full_name AS doctor, d.specialization "
                   "FROM prescriptions rx JOIN visits v ON rx.visit_id=v.visit_id JOIN patients p ON v.patient_id=p.patient_id "
                   "JOIN doctors d ON v.doctor_id=d.doctor_id WHERE rx.prescription_id=%s", (rid,))
    if not rx:
        flash("Prescription not found.", "danger"); return redirect(url_for("prescriptions.index"))
    items = fetch_all("SELECT * FROM prescription_items WHERE prescription_id=%s", (rid,))
    return render_template("prescriptions/print.html", rx=rx, items=items)
