from contextlib import contextmanager

import mysql.connector
from mysql.connector import Error

from config import MYSQL_DATABASE, MYSQL_HOST, MYSQL_PASSWORD, MYSQL_USER

DEFAULT_DOCTORS = [
    ("Dr. Meera Sharma", "Cardiology", "Cardiology", "Mon-Fri", "10:00 AM - 4:00 PM"),
    ("Dr. Arjun Rao", "Orthopedics", "Orthopedics", "Mon-Sat", "9:30 AM - 3:30 PM"),
    ("Dr. Nisha Patel", "Pediatrics", "Pediatrics", "Daily", "10:00 AM - 5:00 PM"),
    ("Dr. Kabir Khan", "Neurology", "Neurology", "Tue, Thu, Sat", "11:00 AM - 3:00 PM"),
    ("Dr. Asha Verma", "Dermatology", "Dermatology", "Mon, Wed, Fri", "12:00 PM - 4:00 PM"),
]


def get_connection():
    return mysql.connector.connect(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        database=MYSQL_DATABASE,
        connection_timeout=3,
    )


@contextmanager
def db_cursor(dictionary=False):
    connection = None
    cursor = None

    try:
        connection = get_connection()
        cursor = connection.cursor(dictionary=dictionary)
        yield cursor
        connection.commit()
    finally:
        if cursor:
            cursor.close()
        if connection and connection.is_connected():
            connection.close()


def get_table_columns(cursor, table_name):
    cursor.execute(f"SHOW COLUMNS FROM `{table_name}`")
    columns = set()

    for row in cursor.fetchall():
        if isinstance(row, dict):
            columns.add(row["Field"])
        else:
            columns.add(row[0])

    return columns


def initialize_database():
    connection = mysql.connector.connect(
        host=MYSQL_HOST,
        user=MYSQL_USER,
        password=MYSQL_PASSWORD,
        connection_timeout=3,
    )
    cursor = connection.cursor()

    try:
        cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{MYSQL_DATABASE}`")
        cursor.execute(f"USE `{MYSQL_DATABASE}`")

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS patients (
                patient_id INT AUTO_INCREMENT PRIMARY KEY,
                patient_name VARCHAR(100) NOT NULL,
                age INT,
                gender VARCHAR(10),
                phone VARCHAR(15),
                email VARCHAR(120),
                address TEXT,
                disease VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS doctors (
                doctor_id INT AUTO_INCREMENT PRIMARY KEY,
                doctor_name VARCHAR(100) NOT NULL,
                specialization VARCHAR(100),
                department VARCHAR(100),
                available_days VARCHAR(100),
                available_time VARCHAR(100),
                phone VARCHAR(15),
                email VARCHAR(100),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS appointments (
                appointment_id INT AUTO_INCREMENT PRIMARY KEY,
                patient_name VARCHAR(100),
                phone VARCHAR(15),
                department VARCHAR(100),
                doctor_name VARCHAR(100),
                appointment_date DATE NOT NULL,
                appointment_time VARCHAR(50),
                status VARCHAR(50) DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        appointment_columns = get_table_columns(cursor, "appointments")
        if "phone" not in appointment_columns:
            cursor.execute("ALTER TABLE appointments ADD COLUMN phone VARCHAR(15) AFTER patient_name")
        if "department" not in appointment_columns:
            cursor.execute("ALTER TABLE appointments ADD COLUMN department VARCHAR(100) AFTER phone")

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS chat_history (
                chat_id INT AUTO_INCREMENT PRIMARY KEY,
                user_message TEXT,
                bot_reply TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )

        doctor_columns = get_table_columns(cursor, "doctors")
        name_column = "doctor_name" if "doctor_name" in doctor_columns else "name"
        time_column = "available_time" if "available_time" in doctor_columns else "opd_time"

        for doctor_name, specialization, department, days, time in DEFAULT_DOCTORS:
            cursor.execute(f"SELECT COUNT(*) FROM doctors WHERE `{name_column}` = %s", (doctor_name,))
            if cursor.fetchone()[0]:
                continue

            columns = [name_column, "department", "available_days", time_column]
            values = [doctor_name, department, days, time]

            if "specialization" in doctor_columns:
                columns.insert(1, "specialization")
                values.insert(1, specialization)

            placeholders = ", ".join(["%s"] * len(columns))
            column_sql = ", ".join(f"`{column}`" for column in columns)
            cursor.execute(
                f"INSERT INTO doctors({column_sql}) VALUES({placeholders})",
                values,
            )

        connection.commit()
        return True
    finally:
        cursor.close()
        connection.close()


def is_database_available():
    try:
        connection = get_connection()
        connection.close()
        return True
    except Error:
        return False


def save_chat(user_message, bot_reply):
    try:
        with db_cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO chat_history(user_message, bot_reply)
                VALUES(%s, %s)
                """,
                (user_message, bot_reply),
            )
        return True
    except Error:
        return False


def create_patient(name, phone, email="", notes=""):
    with db_cursor() as cursor:
        columns = get_table_columns(cursor, "patients")

        if "patient_name" in columns:
            insert_columns = ["patient_name", "phone", "email"]
            values = [name, phone, email]

            if "disease" in columns:
                insert_columns.append("disease")
                values.append(notes)
            elif "notes" in columns:
                insert_columns.append("notes")
                values.append(notes)
        else:
            insert_columns = ["name", "phone", "email", "notes"]
            values = [name, phone, email, notes]

        placeholders = ", ".join(["%s"] * len(insert_columns))
        column_sql = ", ".join(f"`{column}`" for column in insert_columns)
        cursor.execute(
            f"INSERT INTO patients({column_sql}) VALUES({placeholders})",
            values,
        )


def create_appointment(patient_name, phone, department, doctor_name, appointment_date, appointment_time):
    with db_cursor() as cursor:
        columns = get_table_columns(cursor, "appointments")
        field_values = {
            "patient_name": patient_name,
            "phone": phone,
            "department": department,
            "doctor_name": doctor_name,
            "appointment_date": appointment_date,
            "appointment_time": appointment_time,
            "status": "pending",
        }
        insert_columns = [column for column in field_values if column in columns]
        values = [field_values[column] for column in insert_columns]
        placeholders = ", ".join(["%s"] * len(insert_columns))
        column_sql = ", ".join(f"`{column}`" for column in insert_columns)

        cursor.execute(
            f"INSERT INTO appointments({column_sql}) VALUES({placeholders})",
            values,
        )


def list_doctors():
    with db_cursor(dictionary=True) as cursor:
        columns = get_table_columns(cursor, "doctors")
        name_column = "doctor_name" if "doctor_name" in columns else "name"
        time_column = "available_time" if "available_time" in columns else "opd_time"

        cursor.execute(
            f"""
            SELECT
                `{name_column}` AS name,
                department,
                available_days,
                `{time_column}` AS opd_time
            FROM doctors
            ORDER BY department, `{name_column}`
            """
        )
        return cursor.fetchall()
