"""Login / logout."""
from flask import Blueprint, render_template, request, redirect, url_for, session, flash
from werkzeug.security import check_password_hash
from db import fetch_one

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            flash("Enter username and password.", "danger")
            return render_template("login.html")
        user = fetch_one(
            "SELECT u.user_id, u.full_name, u.password_hash, r.role_name "
            "FROM users u JOIN roles r ON u.role_id = r.role_id "
            "WHERE u.username=%s AND u.is_active=1", (username,))
        if user and check_password_hash(user["password_hash"], password):
            session.clear()
            session.permanent = True            # enables the 30-minute expiry
            session["user_id"] = user["user_id"]
            session["name"] = user["full_name"]
            session["role"] = user["role_name"]
            doc = fetch_one("SELECT doctor_id FROM doctors WHERE user_id=%s", (user["user_id"],))
            session["doctor_id"] = doc["doctor_id"] if doc else None   # set only for doctor logins
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "danger")   # same message for both: safer
    return render_template("login.html")

@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth.login"))
