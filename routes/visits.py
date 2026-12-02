"""Modules 6 + 7: consultation records and prescriptions (doctor/admin only)."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from db import fetch_all, fetch_one, execute
from auth_utils import role_required

visits_bp = Blueprint("visits", __name__, url_prefix="/visits")
CLINICAL = ("Administrator", "Doctor")

@visits_bp.route("/")
@role_required(*CLINICAL)
def index():
    q = request.args.get("q", "").strip()
    sql = ("SELECT v.*, p.full_name AS patient, p.patient_code, d.full_name AS doctor FROM visits v "
           "JOIN patients p ON v.patient_id=p.patient_id JOIN doctors d ON v.doctor_id=d.doctor_id "
           "WHERE (p.full_name LIKE %s OR p.patient_code LIKE %s OR v.notes LIKE %s)")
    params = [f"%{q}%"] * 3
    if session.get("doctor_id"): sql += " AND v.doctor_id=%s"; params.append(session["doctor_id"])
    return render_template("visits/list.html", rows=fetch_all(sql + " ORDER BY v.visit_date DESC, v.visit_id DESC", tuple(params)), q=q)

@visits_bp.route("/new", methods=["GET", "POST"])
@role_required(*CLINICAL)
def new():
    """Start from a queue entry, an appointment, or a patient profile."""
    g = request.values
    ctx = {"patient_id": g.get("patient_id"), "doctor_id": session.get("doctor_id"),
           "appointment_id": g.get("appointment_id"), "queue_id": g.get("queue_id")}
    if ctx["queue_id"]:
        q = fetch_one("SELECT * FROM patient_queue WHERE queue_id=%s", (ctx["queue_id"],))
        if q: ctx.update(patient_id=q["patient_id"], doctor_id=ctx["doctor_id"] or q["doctor_id"], appointment_id=q["appointment_id"])
    elif ctx["appointment_id"]:
        a = fetch_one("SELECT * FROM appointments WHERE appointment_id=%s", (ctx["appointment_id"],))
        if a: ctx.update(patient_id=a["patient_id"], doctor_id=ctx["doctor_id"] or a["doctor_id"])
    patient = fetch_one("SELECT * FROM patients WHERE patient_id=%s", (ctx["patient_id"],)) if ctx["patient_id"] else None
    if not patient:
        flash("Open the visit from a queue entry, appointment or patient profile.", "warning")
        return redirect(url_for("patients.index"))
    if request.method == "POST":
        f = request.form
        doctor_id = ctx["doctor_id"] or f.get("doctor_id")
        if not doctor_id or not f.get("notes", "").strip():
            flash("Doctor and consultation notes are required.", "danger")
        else:
            vid = execute("INSERT INTO visits (patient_id, doctor_id, appointment_id, visit_date, notes, observations) "
                          "VALUES (%s,%s,%s,CURDATE(),%s,%s)",
                          (patient["patient_id"], doctor_id, ctx["appointment_id"], f["notes"].strip(), f.get("observations", "").strip()))
            # prescription items exactly as typed by the doctor (nothing is suggested by the system)
            items = [(m.strip(), d.strip(), fr.strip(), du.strip()) for m, d, fr, du in zip(
                f.getlist("medicine"), f.getlist("dosage"), f.getlist("frequency"), f.getlist("duration")) if m.strip()]
            if items:
                pid = execute("INSERT INTO prescriptions (visit_id) VALUES (%s)", (vid,))
                for it in items:
                    execute("INSERT INTO prescription_items (prescription_id, medicine_name, dosage, frequency, duration) "
                            "VALUES (%s,%s,%s,%s,%s)", (pid, *[x or "-" for x in it]))
            # keep modules in sync: appointment + queue become Completed
            if ctx["appointment_id"]:
                execute("UPDATE appointments SET status='Completed' WHERE appointment_id=%s", (ctx["appointment_id"],))
                execute("UPDATE patient_queue SET status='Completed' WHERE appointment_id=%s AND queue_date=CURDATE()", (ctx["appointment_id"],))
            if ctx["queue_id"]:
                execute("UPDATE patient_queue SET status='Completed' WHERE queue_id=%s", (ctx["queue_id"],))
            flash("Visit record saved.", "success")
            return redirect(url_for("visits.detail", vid=vid))
    doctors = fetch_all("SELECT doctor_id, full_name FROM doctors")
    return render_template("visits/form.html", patient=patient, ctx=ctx, doctors=doctors)

@visits_bp.route("/<int:vid>")
@role_required(*CLINICAL)
def detail(vid):
    v = fetch_one("SELECT v.*, p.full_name AS patient, p.patient_code, p.age, p.gender, d.full_name AS doctor FROM visits v "
                  "JOIN patients p ON v.patient_id=p.patient_id JOIN doctors d ON v.doctor_id=d.doctor_id WHERE v.visit_id=%s", (vid,))
    if not v:
        flash("Visit not found.", "danger"); return redirect(url_for("visits.index"))
    rx = fetch_one("SELECT * FROM prescriptions WHERE visit_id=%s", (vid,))
    items = fetch_all("SELECT * FROM prescription_items WHERE prescription_id=%s", (rx["prescription_id"],)) if rx else []
    bill = fetch_one("SELECT bill_id FROM bills WHERE visit_id=%s", (vid,))
    return render_template("visits/detail.html", v=v, rx=rx, items=items, bill=bill)
