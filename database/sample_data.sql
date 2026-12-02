-- Fictional demo data only. Users are created by seed_users.py (hashed passwords).
USE ashwini_clinic_db;

INSERT INTO roles (role_name) VALUES ('Administrator'),('Receptionist'),('Doctor');

INSERT INTO doctors (full_name, specialization, phone) VALUES
 ('Dr. Ashwini Rao','General Physician','9000000001'),
 ('Dr. Ramesh Kumar','Pediatrics','9000000002');

INSERT INTO doctor_schedules (doctor_id, day_of_week, start_time, end_time) VALUES
 (1,'Mon','09:00','13:00'),(1,'Wed','09:00','13:00'),(1,'Fri','09:00','13:00'),
 (2,'Tue','10:00','14:00'),(2,'Thu','10:00','14:00');

INSERT INTO patients (patient_code, full_name, age, gender, phone, address) VALUES
 ('AC-0001','Test Patient One',34,'Male','9111111111','Mahadevapura, Bengaluru'),
 ('AC-0002','Test Patient Two',28,'Female','9222222222','Whitefield, Bengaluru');

INSERT INTO appointments (patient_id, doctor_id, appointment_date, appointment_time, reason, status) VALUES
 (1,1,CURDATE(),'09:30','Fever and cold','Scheduled'),
 (2,2,CURDATE(),'10:30','Routine check-up','Confirmed');
