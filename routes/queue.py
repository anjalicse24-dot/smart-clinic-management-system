"""Module 5: token-based patient queue (resets every day)."""
import mysql.connector
from flask import Blueprint, render_template, request, redirect, url_for, flash
from db import fetch_all, fetch_one, execute
from auth_utils import role_required

queue_bp = Blueprint("queue", __name__, url_prefix="/queue")
ALL = ("Administrator", "Receptionist", "Doctor")
STAFF = ("Administrator", "Receptionist")
QSTATUS = ("Waiting", "In Consultation", "Completed", "Skipped")

def next_token():
    r = fetch_one("SELECT COALESCE(MAX(token_number),0)+1 AS n FROM patient_queue WHERE queue_date=CURDATE()")
    return r["n"]

@queue_bp.route("/")
@role_required(*ALL)
def index():
    rows = fetch_all("SELECT q.*, p.full_name AS patient, p.patient_code, d.full_name AS doctor FROM patient_queue q "
                     "JOIN patients p ON q.patient_id=p.patient_id JOIN doctors d ON q.doctor_id=d.doctor_id "
                     "WHERE q.queue_date=CURDATE() ORDER BY q.token_number")
    appts = fetch_all("SELECT a.appointment_id, a.appointment_time, p.full_name AS patient FROM appointments a "
                      "JOIN patients p ON a.patient_id=p.patient_id WHERE a.appointment_date=CURDATE() "
                      "AND a.status IN ('Scheduled','Confirmed') AND a.appointment_id NOT IN "
                      "(SELECT appointment_id FROM patient_queue WHERE queue_date=CURDATE() AND appointment_id IS NOT NULL) "
                      "ORDER BY a.appointment_time")
    patients = fetch_all("SELECT patient_id, patient_code, full_name FROM patients ORDER BY full_name")
    doctors = fetch_all("SELECT doctor_id, full_name FROM doctors WHERE is_available=1")
    return render_template("queue/index.html", rows=rows, appts=appts, patients=patients, doctors=doctors,
                           serving=[r for r in rows if r["status"] == "In Consultation"])

@queue_bp.route("/add", methods=["POST"])
@role_required(*STAFF)
def add():
    """Token for an appointment (appointment_id given) or a walk-in (patient + doctor)."""
    f = request.form
    if f.get("appointment_id"):
        a = fetch_one("SELECT * FROM appointments WHERE appointment_id=%s", (f["appointment_id"],))
        if not a: flash("Appointment not found.", "danger"); return redirect(url_for("queue.index"))
        pid, did, aid = a["patient_id"], a["doctor_id"], a["appointment_id"]
    elif f.get("patient_id") and f.get("doctor_id"):
        pid, did, aid = f["patient_id"], f["doctor_id"], None
    else:
        flash("Select an appointment, or a patient and doctor for a walk-in.", "danger")
        return redirect(url_for("queue.index"))
    try:
        tok = next_token()
        execute("INSERT INTO patient_queue (appointment_id, patient_id, doctor_id, token_number, queue_date) "
                "VALUES (%s,%s,%s,%s,CURDATE())", (aid, pid, did, tok))
        flash(f"Token {tok} generated.", "success")
    except mysql.connector.IntegrityError:
        flash("Could not generate token, please try again.", "danger")
    return redirect(url_for("queue.index"))

@queue_bp.route("/<int:qid>/status", methods=["POST"])
@role_required(*ALL)
def status(qid):
    s = request.form.get("status")
    if s in QSTATUS:
        execute("UPDATE patient_queue SET status=%s WHERE queue_id=%s", (s, qid))
        flash(f"Queue status: {s}.", "success")
    return redirect(url_for("queue.index"))
