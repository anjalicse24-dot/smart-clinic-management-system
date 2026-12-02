"""User management (administrator only). Passwords are always hashed."""
import mysql.connector
from flask import Blueprint, render_template, request, redirect, url_for, flash
from werkzeug.security import generate_password_hash
from db import fetch_all, execute
from auth_utils import role_required

users_bp = Blueprint("users", __name__, url_prefix="/users")

@users_bp.route("/", methods=["GET", "POST"])
@role_required("Administrator")
def index():
    if request.method == "POST":
        f = request.form
        name, uname, pwd, role_id = f.get("full_name", "").strip(), f.get("username", "").strip(), f.get("password", ""), f.get("role_id")
        if not (name and uname and role_id) or len(pwd) < 6:
            flash("All fields are required; password needs at least 6 characters.", "danger")
        else:
            try:
                uid = execute("INSERT INTO users (full_name, username, password_hash, role_id) VALUES (%s,%s,%s,%s)",
                              (name, uname, generate_password_hash(pwd), role_id))
                if f.get("doctor_id"):   # link a Doctor login to a doctor profile
                    execute("UPDATE doctors SET user_id=%s WHERE doctor_id=%s AND user_id IS NULL", (uid, f["doctor_id"]))
                flash("User created.", "success")
            except mysql.connector.IntegrityError:
                flash("That username already exists.", "danger")
        return redirect(url_for("users.index"))
    return render_template("users/index.html",
        users=fetch_all("SELECT u.*, r.role_name FROM users u JOIN roles r ON u.role_id=r.role_id ORDER BY u.user_id"),
        roles=fetch_all("SELECT * FROM roles"),
        doctors=fetch_all("SELECT doctor_id, full_name FROM doctors WHERE user_id IS NULL"))

@users_bp.route("/<int:uid>/toggle", methods=["POST"])
@role_required("Administrator")
def toggle(uid):
    from flask import session
    if uid == session["user_id"]:
        flash("You cannot deactivate your own account.", "danger")
    else:
        execute("UPDATE users SET is_active = 1 - is_active WHERE user_id=%s", (uid,))
        flash("User status changed.", "success")
    return redirect(url_for("users.index"))
