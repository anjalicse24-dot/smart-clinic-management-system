"""Module 2: patient registration, search, profile, update."""
import random, string
import mysql.connector
from flask import Blueprint, render_template, request, redirect, url_for, flash
from db import fetch_all, fetch_one, execute
from auth_utils import role_required

patients_bp = Blueprint("patients", __name__, url_prefix="/patients")
STAFF = ("Administrator", "Receptionist")
ALL = ("Administrator", "Receptionist", "Doctor")

def read_form():
    """Read + validate the patient form. Returns (data, error_message)."""
    d = {k: request.form.get(k, "").strip() for k in ("full_name", "age", "gender", "phone", "address")}
    err = None
    if not d["full_name"]: err = "Name is required."
    elif not d["age"].isdigit() or not 0 <= int(d["age"]) <= 120: err = "Enter a valid age (0-120)."
    elif d["gender"] not in ("Male", "Female", "Other"): err = "Select a gender."
    elif not (d["phone"].isdigit() and len(d["phone"]) == 10): err = "Phone must be 10 digits."
    return d, err

@patients_bp.route("/")
@role_required(*ALL)
def index():
    q = request.args.get("q", "").strip()
    like = f"%{q}%"
    rows = fetch_all("SELECT * FROM patients WHERE patient_code LIKE %s OR full_name LIKE %s "
                     "OR phone LIKE %s ORDER BY patient_id DESC", (like, like, like))
    return render_template("patients/list.html", rows=rows, q=q)

@patients_bp.route("/new", methods=["GET", "POST"])
@role_required(*STAFF)
def new():
    d = {}
    if request.method == "POST":
        d, err = read_form()
        if err:
            flash(err, "danger")
        else:
            try:
                tmp = "T" + "".join(random.choices(string.ascii_uppercase, k=10))
                pid = execute("INSERT INTO patients (patient_code, full_name, age, gender, phone, address) "
                              "VALUES (%s,%s,%s,%s,%s,%s)",
                              (tmp, d["full_name"], d["age"], d["gender"], d["phone"], d["address"]))
                execute("UPDATE patients SET patient_code=%s WHERE patient_id=%s", (f"AC-{pid:04d}", pid))
                flash(f"Patient registered with ID AC-{pid:04d}.", "success")
                return redirect(url_for("patients.profile", pid=pid))
            except mysql.connector.IntegrityError:
                flash("A patient with the same name and phone is already registered.", "danger")
    return render_template("patients/form.html", p=d, title="Register New Patient")

@patients_bp.route("/<int:pid>/edit", methods=["GET", "POST"])
@role_required(*STAFF)
def edit(pid):
    p = fetch_one("SELECT * FROM patients WHERE patient_id=%s", (pid,))
    if not p:
        flash("Patient not found.", "danger"); return redirect(url_for("patients.index"))
    if request.method == "POST":
        d, err = read_form()
        if err:
            flash(err, "danger"); p.update(d)
        else:
            try:
                execute("UPDATE patients SET full_name=%s, age=%s, gender=%s, phone=%s, address=%s "
                        "WHERE patient_id=%s", (d["full_name"], d["age"], d["gender"], d["phone"], d["address"], pid))
                flash("Patient updated.", "success")
                return redirect(url_for("patients.profile", pid=pid))
            except mysql.connector.IntegrityError:
                flash("Another patient has the same name and phone.", "danger")
    return render_template("patients/form.html", p=p, title="Update Patient")

@patients_bp.route("/<int:pid>")
@role_required(*ALL)
def profile(pid):
    p = fetch_one("SELECT * FROM patients WHERE patient_id=%s", (pid,))
    if not p:
        flash("Patient not found.", "danger"); return redirect(url_for("patients.index"))
    appts = fetch_all("SELECT a.*, d.full_name AS doctor FROM appointments a JOIN doctors d "
                      "ON a.doctor_id=d.doctor_id WHERE a.patient_id=%s ORDER BY appointment_date DESC", (pid,))
    visits = fetch_all("SELECT v.*, d.full_name AS doctor FROM visits v JOIN doctors d "
                       "ON v.doctor_id=d.doctor_id WHERE v.patient_id=%s ORDER BY visit_date DESC, visit_id DESC", (pid,))
    bills = fetch_all("SELECT * FROM bills WHERE patient_id=%s ORDER BY bill_id DESC", (pid,))
    return render_template("patients/profile.html", p=p, appts=appts, visits=visits, bills=bills)
