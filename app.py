"""Main Flask application. Run:  python app.py"""
from datetime import timedelta
from flask import Flask, render_template, redirect, url_for, session
from config import Config
from db import fetch_one, fetch_all
from auth_utils import login_required
from routes.auth import auth_bp

app = Flask(__name__)
app.config["SECRET_KEY"] = Config.SECRET_KEY
app.permanent_session_lifetime = timedelta(minutes=Config.SESSION_MINUTES)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.register_blueprint(auth_bp)
from routes.patients import patients_bp
from routes.appointments import appointments_bp
from routes.doctors import doctors_bp
from routes.queue import queue_bp
from routes.visits import visits_bp
from routes.prescriptions import prescriptions_bp
from routes.billing import billing_bp
from routes.reports import reports_bp
from routes.users import users_bp
for bp in (patients_bp, appointments_bp, doctors_bp, queue_bp, visits_bp,
           prescriptions_bp, billing_bp, reports_bp, users_bp):
    app.register_blueprint(bp)

@app.route("/")
def home():
    return redirect(url_for("dashboard") if "user_id" in session else url_for("auth.login"))

@app.route("/dashboard")
@login_required
def dashboard():
    stats = {
        "patients": fetch_one("SELECT COUNT(*) AS c FROM patients")["c"],
        "today": fetch_one("SELECT COUNT(*) AS c FROM appointments "
                           "WHERE appointment_date=CURDATE()")["c"],
        "pending": fetch_one("SELECT COUNT(*) AS c FROM appointments "
                             "WHERE status IN ('Scheduled','Confirmed')")["c"],
        "completed": fetch_one("SELECT COUNT(*) AS c FROM appointments "
                               "WHERE status='Completed'")["c"],
        "queue": fetch_one("SELECT COUNT(*) AS c FROM patient_queue WHERE queue_date=CURDATE() "
                           "AND status IN ('Waiting','In Consultation')")["c"],
    }
    bill = fetch_one("SELECT COALESCE(SUM(total_amount),0) AS total, "
                     "COALESCE(SUM(amount_paid),0) AS paid FROM bills")
    stats["billed"], stats["collected"] = bill["total"], bill["paid"]
    chart = fetch_all("SELECT status, COUNT(*) AS c FROM appointments GROUP BY status")
    recent = fetch_all(
        "SELECT a.appointment_date, a.appointment_time, a.status, p.full_name AS patient, "
        "d.full_name AS doctor FROM appointments a "
        "JOIN patients p ON a.patient_id=p.patient_id "
        "JOIN doctors d ON a.doctor_id=d.doctor_id "
        "ORDER BY a.appointment_date DESC, a.appointment_time DESC LIMIT 8")
    return render_template("dashboard.html", stats=stats, chart=chart, recent=recent)

if __name__ == "__main__":
    app.run(debug=True,use_debugger=False)
