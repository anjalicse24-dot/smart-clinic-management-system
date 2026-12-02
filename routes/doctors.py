"""Module 4: doctors, specialization, availability, weekly schedule."""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from db import fetch_all, fetch_one, execute
from auth_utils import role_required

doctors_bp = Blueprint("doctors", __name__, url_prefix="/doctors")
ALL = ("Administrator", "Receptionist", "Doctor")
DAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")

@doctors_bp.route("/")
@role_required(*ALL)
def index():
    return render_template("doctors/list.html", rows=fetch_all("SELECT * FROM doctors ORDER BY full_name"))

@doctors_bp.route("/new", methods=["GET", "POST"])
@doctors_bp.route("/<int:did>/edit", methods=["GET", "POST"])
@role_required("Administrator")
def form(did=0):
    d = fetch_one("SELECT * FROM doctors WHERE doctor_id=%s", (did,)) if did else {"is_available": 1}
    if request.method == "POST":
        f = request.form
        d = {"full_name": f.get("full_name", "").strip(), "specialization": f.get("specialization", "").strip(),
             "phone": f.get("phone", "").strip(), "is_available": 1 if f.get("is_available") else 0}
        if not d["full_name"] or not d["specialization"]:
            flash("Name and specialization are required.", "danger")
        elif d["phone"] and not (d["phone"].isdigit() and len(d["phone"]) == 10):
            flash("Phone must be 10 digits.", "danger")
        else:
            if did:
                execute("UPDATE doctors SET full_name=%s, specialization=%s, phone=%s, is_available=%s WHERE doctor_id=%s",
                        (d["full_name"], d["specialization"], d["phone"], d["is_available"], did))
            else:
                did = execute("INSERT INTO doctors (full_name, specialization, phone, is_available) VALUES (%s,%s,%s,%s)",
                              (d["full_name"], d["specialization"], d["phone"], d["is_available"]))
            flash("Doctor saved.", "success")
            return redirect(url_for("doctors.profile", did=did))
    return render_template("doctors/form.html", d=d, did=did)

@doctors_bp.route("/<int:did>")
@role_required(*ALL)
def profile(did):
    d = fetch_one("SELECT * FROM doctors WHERE doctor_id=%s", (did,))
    if not d:
        flash("Doctor not found.", "danger"); return redirect(url_for("doctors.index"))
    sched = fetch_all("SELECT * FROM doctor_schedules WHERE doctor_id=%s ORDER BY FIELD(day_of_week,'Mon','Tue','Wed','Thu','Fri','Sat','Sun'), start_time", (did,))
    appts = fetch_all("SELECT a.*, p.full_name AS patient FROM appointments a JOIN patients p ON a.patient_id=p.patient_id "
                      "WHERE a.doctor_id=%s AND a.appointment_date>=CURDATE() ORDER BY appointment_date, appointment_time", (did,))
    return render_template("doctors/profile.html", d=d, sched=sched, appts=appts, days=DAYS)

@doctors_bp.route("/<int:did>/schedule", methods=["POST"])
@role_required("Administrator")
def add_schedule(did):
    f = request.form
    if f.get("day") in DAYS and f.get("start") and f.get("end") and f["start"] < f["end"]:
        execute("INSERT INTO doctor_schedules (doctor_id, day_of_week, start_time, end_time) VALUES (%s,%s,%s,%s)",
                (did, f["day"], f["start"], f["end"]))
        flash("Schedule added.", "success")
    else:
        flash("Choose a day and a valid start/end time.", "danger")
    return redirect(url_for("doctors.profile", did=did))

@doctors_bp.route("/schedule/<int:sid>/delete", methods=["POST"])
@role_required("Administrator")
def delete_schedule(sid):
    row = fetch_one("SELECT doctor_id FROM doctor_schedules WHERE schedule_id=%s", (sid,))
    execute("DELETE FROM doctor_schedules WHERE schedule_id=%s", (sid,))
    flash("Schedule removed.", "success")
    return redirect(url_for("doctors.profile", did=row["doctor_id"]) if row else url_for("doctors.index"))
