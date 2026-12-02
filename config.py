"""Configuration. Change DB_PASSWORD to YOUR MySQL root password."""
import os

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "change-this-secret-key-before-demo")
    DB_HOST = "localhost"
    DB_PORT = 3309
    DB_USER = "root"
    DB_PASSWORD = "Anjali@123"   
    DB_NAME = "ashwini_clinic_db"
    SESSION_MINUTES = 30                  # auto logout after 30 min idle
