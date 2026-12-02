# Smart Clinic Management System - Ashwini Clinic
VTU BCS586 Entrepreneurship Mini Project. Flask + MySQL + Bootstrap 5.

## 1. Introduction & Objectives
A centralized web app for Ashwini Clinic (Mahadevapura, Bengaluru) to manage patients, appointments,
doctors, a token queue, consultation records, prescriptions, billing and reports, with role-based login.
(Administrative recordkeeping only - no automated diagnosis or medicine suggestions.)

## 2. Setup
1. Install Python 3.10+ and MySQL 8 (+ Workbench).
2. `python -m venv venv` -> `venv\Scripts\activate` (Windows) or `source venv/bin/activate`
3. `pip install -r requirements.txt`
4. Edit `config.py` -> set `DB_PASSWORD`.
5. In MySQL Workbench run `database/schema.sql`, then `database/sample_data.sql`.
6. `python seed_users.py` (creates demo users with hashed passwords)
7. `python app.py` -> http://127.0.0.1:5000

Logins (fictional): admin/Admin@123, reception/Recep@123, drashwini/Doctor@123

## 3. Roles
- Administrator: everything (users, doctors, schedules, reports, billing, visits).
- Receptionist: patients, appointments, queue, billing.
- Doctor: own appointments, queue, visit records, prescriptions.

## 4. Architecture
Browser -> Flask routes (routes/*.py, blueprints) -> db.py (parameterized SQL) -> MySQL.
Templates (Jinja2 + Bootstrap) render the pages. Auth = session + `@role_required`.

## 5. ER diagram
```mermaid
erDiagram
  roles ||--o{ users : has
  users ||--o| doctors : "login of"
  patients ||--o{ appointments : books
  doctors ||--o{ appointments : attends
  doctors ||--o{ doctor_schedules : works
  appointments ||--o| patient_queue : "gets token"
  patients ||--o{ visits : has
  doctors ||--o{ visits : conducts
  visits ||--o| prescriptions : has
  prescriptions ||--o{ prescription_items : lists
  visits ||--o| bills : billed
  bills ||--o{ bill_items : contains
```

## 6. Workflow
```mermaid
flowchart LR
  A[Register patient] --> B[Book appointment] --> C[Generate token] --> D[Consultation + prescription] --> E[Bill + receipt] --> F[Reports]
```

## 7. Test cases
| # | Action | Expected |
|---|--------|----------|
| 1 | Login with wrong password | "Invalid username or password" |
| 2 | Register patient twice (same name+phone) | Duplicate error |
| 3 | Book 2 appointments same doctor/date/time | Second is rejected |
| 4 | Generate token for today's appointment | Token appears in Queue |
| 5 | Queue: Call in -> Consult -> save visit | Visit saved; queue + appointment = Completed |
| 6 | Create bill with partial payment | Status "Partially Paid"; add payment -> "Paid" |
| 7 | Login as reception, open /visits/ | Redirected with "no permission" |
| 8 | Restart app | All data still present (stored in MySQL) |

## 8. Future enhancements
Edit/delete audit logs, SMS reminders, CSV export, password change page, online payments.
