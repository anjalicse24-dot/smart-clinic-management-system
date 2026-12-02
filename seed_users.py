"""Run ONCE after sample_data.sql. Creates demo users with HASHED passwords."""
import mysql.connector
from werkzeug.security import generate_password_hash
from config import Config

USERS = [  # full name, username, password, role name
    ("Clinic Admin", "admin", "Admin@123", "Administrator"),
    ("Front Desk", "reception", "Recep@123", "Receptionist"),
    ("Dr. Ashwini Rao", "drashwini", "Doctor@123", "Doctor"),
]

conn = mysql.connector.connect(host=Config.DB_HOST, port=Config.DB_PORT, user=Config.DB_USER,
                               password=Config.DB_PASSWORD, database=Config.DB_NAME)
cur = conn.cursor()
for name, uname, pwd, role in USERS:
    cur.execute("SELECT role_id FROM roles WHERE role_name=%s", (role,))
    role_id = cur.fetchone()[0]
    cur.execute("INSERT INTO users (full_name, username, password_hash, role_id) "
                "VALUES (%s,%s,%s,%s)", (name, uname, generate_password_hash(pwd), role_id))
# link the doctor login to the doctor record
cur.execute("UPDATE doctors SET user_id=(SELECT user_id FROM users WHERE username='drashwini') "
            "WHERE doctor_id=1")
conn.commit()
print("Users created: admin / reception / drashwini")
conn.close()
