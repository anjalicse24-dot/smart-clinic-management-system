"""Module 3: book, list, reschedule, cancel, change status."""
from datetime import datetime, date
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from db import fetch_all, fetch_one, execute
from auth_utils import role_required

appointments_bp = Blueprint("appointments", __name__, url_prefix="/appointments")
STAFF = ("Administrator", "Receptionist")
ALL = ("Administrator", "Receptionist", "Doctor")
STATUSES = ("Scheduled", "Confirmed", "Completed", "Cancelled")

def hhmm(t):
    """MySQL TIME comes back as timedelta; convert to 'HH:MM' for the form."""
    secs = int(t.total_seconds()); return f"{secs // 3600:02d}:{secs % 3600 // 60:02d}"

def slot_taken(doctor_id, day, time, exclude=0):
    return fetch_one("SELECT 1 AS x FROM appointments WHERE doctor_id=%s AND appointment_date=%s "
                     "AND appointment_time=%s AND status<>'Cancelled' AND appointment_id<>%s",
                     (doctor_id, day, time, exclude))

def form_lists():
    return (fetch_all("SELECT patient_id, patient_code, full_name FROM patients ORDER BY full_name"),
            fetch_all("SELECT doctor_id, full_name, specialization FROM doctors WHERE is_available=1"))

@appointments_bp.route("/")
@role_required(*ALL)
def index():
    day, status, q = request.args.get("date", ""), request.args.get("status", ""), request.args.get("q", "").strip()
    sql = ("SELECT a.*, p.full_name AS patient, p.patient_code, d.full_name AS doctor FROM appointments a "
           "JOIN patients p ON a.patient_id=p.patient_id JOIN doctors d ON a.doctor_id=d.doctor_id WHERE 1=1")
    params = []
    if day: sql += " AND a.appointment_date=%s"; params.append(day)
    if status: sql += " AND a.status=%s"; params.append(status)
    if q: sql += " AND (p.full_name LIKE %s OR p.patient_code LIKE %s)"; params += [f"%{q}%"] * 2
    if session.get("doctor_id"): sql += " AND a.doctor_id=%s"; params.append(session["doctor_id"])
    rows = fetch_all(sql + " ORDER BY a.appointment_date DESC, a.appointment_time", tuple(params))
    return render_template("appointments/list.html", rows=rows, day=day, status=status, q=q, statuses=STATUSES)

@appointments_bp.route("/new", methods=["GET", "POST"])
@appointments_bp.route("/<int:aid>/edit", methods=["GET", "POST"])
@role_required(*STAFF)
def book(aid=0):
    """One view for booking (aid=0) and rescheduling (aid>0)."""
    a = fetch_one("SELECT * FROM appointments WHERE appointment_id=%s", (aid,)) if aid else {}
    if aid and not a:
        flash("Appointment not found.", "danger"); return redirect(url_for("appointments.index"))
    if aid: a["appointment_time"] = hhmm(a["appointment_time"])
    elif request.args.get("patient_id"): a = {"patient_id": int(request.args["patient_id"])}
    if request.method == "POST":
        f = request.form
        a = {"patient_id": f.get("patient_id"), "doctor_id": f.get("doctor_id"), "appointment_date": f.get("date"),
             "appointment_time": f.get("time"), "reason": f.get("reason", "").strip(), "status": f.get("status", "Scheduled")}
        try:
            day = datetime.strptime(a["appointment_date"], "%Y-%m-%d").date()
            datetime.strptime(a["appointment_time"], "%H:%M")
        except (ValueError, TypeError):
            flash("Enter a valid date and time.", "danger"); day = None
        if day and not (a["patient_id"] and a["doctor_id"]):
            flash("Select a patient and a doctor.", "danger")
        elif day and day < date.today() and not aid:
            flash("Cannot book an appointment in the past.", "danger")
        elif day and a["status"] not in STATUSES:
            flash("Invalid status.", "danger")
        elif day and slot_taken(a["doctor_id"], a["appointment_date"], a["appointment_time"], aid):
            flash("That doctor already has an appointment in this time slot.", "danger")
        elif day:
            if aid:
                execute("UPDATE appointments SET patient_id=%s, doctor_id=%s, appointment_date=%s, appointment_time=%s, "
                        "reason=%s, status=%s WHERE appointment_id=%s",
                        (a["patient_id"], a["doctor_id"], a["appointment_date"], a["appointment_time"], a["reason"], a["status"], aid))
                flash("Appointment updated.", "success")
            else:
                execute("INSERT INTO appointments (patient_id, doctor_id, appointment_date, appointment_time, reason) "
                        "VALUES (%s,%s,%s,%s,%s)", (a["patient_id"], a["doctor_id"], a["appointment_date"], a["appointment_time"], a["reason"]))
                flash("Appointment booked.", "success")
            return redirect(url_for("appointments.index"))
    patients, doctors = form_lists()
    return render_template("appointments/form.html", a=a, aid=aid, patients=patients, doctors=doctors, statuses=STATUSES)

@appointments_bp.route("/<int:aid>/status", methods=["POST"])
@role_required(*ALL)
def set_status(aid):
    s = request.form.get("status")
    if s in STATUSES:
        execute("UPDATE appointments SET status=%s WHERE appointment_id=%s", (s, aid))
        flash(f"Appointment marked {s}.", "success")
    return redirect(request.referrer or url_for("appointments.index"))
