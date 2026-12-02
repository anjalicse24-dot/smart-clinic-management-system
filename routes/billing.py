"""Module 8: bills, payment status, printable receipt (amounts in rupees)."""
from decimal import Decimal, InvalidOperation
from flask import Blueprint, render_template, request, redirect, url_for, flash
from db import fetch_all, fetch_one, execute
from auth_utils import role_required

billing_bp = Blueprint("billing", __name__, url_prefix="/billing")
STAFF = ("Administrator", "Receptionist")

def status_for(total, paid):
    if paid <= 0: return "Pending"
    return "Paid" if paid >= total else "Partially Paid"

@billing_bp.route("/")
@role_required(*STAFF)
def index():
    q = request.args.get("q", "").strip()
    bills = fetch_all("SELECT b.*, p.full_name AS patient, p.patient_code FROM bills b JOIN patients p ON b.patient_id=p.patient_id "
                      "WHERE p.full_name LIKE %s OR p.patient_code LIKE %s ORDER BY b.bill_id DESC", (f"%{q}%", f"%{q}%"))
    unbilled = fetch_all("SELECT v.visit_id, v.visit_date, p.full_name AS patient FROM visits v JOIN patients p ON v.patient_id=p.patient_id "
                         "WHERE v.visit_id NOT IN (SELECT visit_id FROM bills WHERE visit_id IS NOT NULL) ORDER BY v.visit_id DESC")
    return render_template("billing/list.html", bills=bills, unbilled=unbilled, q=q)

@billing_bp.route("/new", methods=["GET", "POST"])
@role_required(*STAFF)
def new():
    visit = fetch_one("SELECT v.*, p.full_name AS patient, p.patient_code FROM visits v JOIN patients p ON v.patient_id=p.patient_id "
                      "WHERE v.visit_id=%s", (request.values.get("visit_id"),))
    if not visit:
        flash("Choose a visit to bill.", "warning"); return redirect(url_for("billing.index"))
    if fetch_one("SELECT bill_id FROM bills WHERE visit_id=%s", (visit["visit_id"],)):
        flash("This visit already has a bill.", "warning"); return redirect(url_for("billing.index"))
    if request.method == "POST":
        try:
            items = [(d.strip(), Decimal(a)) for d, a in zip(request.form.getlist("description"), request.form.getlist("amount")) if d.strip() and a.strip()]
            paid = Decimal(request.form.get("amount_paid") or "0")
        except InvalidOperation:
            items, paid = [], Decimal(-1)
        total = sum((a for _, a in items), Decimal(0))
        if not items or any(a < 0 for _, a in items) or paid < 0:
            flash("Enter at least one valid charge; amounts cannot be negative.", "danger")
        elif paid > total:
            flash("Amount paid cannot exceed the total.", "danger")
        else:
            bid = execute("INSERT INTO bills (patient_id, visit_id, total_amount, amount_paid, payment_status) VALUES (%s,%s,%s,%s,%s)",
                          (visit["patient_id"], visit["visit_id"], total, paid, status_for(total, paid)))
            for d, a in items:
                execute("INSERT INTO bill_items (bill_id, description, amount) VALUES (%s,%s,%s)", (bid, d, a))
            flash("Bill generated.", "success")
            return redirect(url_for("billing.receipt", bid=bid))
    return render_template("billing/form.html", visit=visit)

@billing_bp.route("/<int:bid>")
@role_required(*STAFF)
def receipt(bid):
    b = fetch_one("SELECT b.*, p.full_name AS patient, p.patient_code, p.phone FROM bills b JOIN patients p ON b.patient_id=p.patient_id WHERE b.bill_id=%s", (bid,))
    if not b:
        flash("Bill not found.", "danger"); return redirect(url_for("billing.index"))
    return render_template("billing/receipt.html", b=b, items=fetch_all("SELECT * FROM bill_items WHERE bill_id=%s", (bid,)))

@billing_bp.route("/<int:bid>/pay", methods=["POST"])
@role_required(*STAFF)
def pay(bid):
    b = fetch_one("SELECT * FROM bills WHERE bill_id=%s", (bid,))
    try: add = Decimal(request.form.get("amount") or "0")
    except InvalidOperation: add = Decimal(-1)
    if not b or add <= 0 or b["amount_paid"] + add > b["total_amount"]:
        flash("Enter a valid payment (not more than the balance).", "danger")
    else:
        paid = b["amount_paid"] + add
        execute("UPDATE bills SET amount_paid=%s, payment_status=%s WHERE bill_id=%s", (paid, status_for(b["total_amount"], paid), bid))
        flash("Payment recorded.", "success")
    return redirect(url_for("billing.receipt", bid=bid))
