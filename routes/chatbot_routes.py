import os
import re
from datetime import date, datetime, timedelta

from mysql.connector import Error

from flask import Blueprint, current_app, jsonify, request, session

from chatbot import DEPARTMENTS, DOCTORS, get_chatbot_response
from database import create_appointment, save_chat
from models.pdf_reader import read_pdf

chatbot_bp = Blueprint('chatbot', __name__)


DEPARTMENT_ALIASES = {
    "cardiology": "Cardiology",
    "cardiologist": "Cardiology",
    "orthopedics": "Orthopedics",
    "orthopedic": "Orthopedics",
    "pediatrics": "Pediatrics",
    "pediatric": "Pediatrics",
    "neurology": "Neurology",
    "neurologist": "Neurology",
    "dermatology": "Dermatology",
    "dermatologist": "Dermatology",
}

DEPARTMENT_SCHEDULES = {
    "Cardiology": {"days": {0, 1, 2, 3, 4}, "time": "10:00"},
    "Orthopedics": {"days": {0, 1, 2, 3, 4, 5}, "time": "09:30"},
    "Pediatrics": {"days": {0, 1, 2, 3, 4, 5, 6}, "time": "10:00"},
    "Neurology": {"days": {1, 3, 5}, "time": "11:00"},
    "Dermatology": {"days": {0, 2, 4}, "time": "12:00"},
}

WEEKDAYS = {
    "monday": 0,
    "mon": 0,
    "tuesday": 1,
    "tue": 1,
    "wednesday": 2,
    "wesnesday": 2,
    "wed": 2,
    "thursday": 3,
    "thu": 3,
    "friday": 4,
    "fri": 4,
    "saturday": 5,
    "sat": 5,
    "sunday": 6,
    "sun": 6,
}


def _looks_like_booking_request(message):
    lower_message = message.lower()
    booking_words = ["appointment", "appoint", "book", "booking", "schedule", "visit"]
    return any(word in lower_message for word in booking_words)


def _looks_like_confirmation_question(message):
    lower_message = message.lower()
    return _looks_like_booking_request(message) and any(
        word in lower_message for word in ["confirm", "confirmed", "confir", "status", "done"]
    )


def _has_date_or_time(message):
    lower_message = message.lower()
    if any(word in lower_message for word in ["any", "current", "available", "today", "tomorrow"]):
        return True

    if re.search(r"\b\d{4}-\d{2}-\d{2}\b", lower_message):
        return True

    if re.search(r"\b\d{1,2}(?::\d{2})?\s*(am|pm)\b", lower_message):
        return True

    return any(weekday in lower_message for weekday in WEEKDAYS)


def _find_department(message):
    lower_message = message.lower()

    for alias, department in DEPARTMENT_ALIASES.items():
        if alias in lower_message:
            return department

    for department in DEPARTMENTS:
        if department in lower_message:
            return department.title()

    return ""


def _find_doctor(message, department):
    lower_message = message.lower()

    for doctor_key, doctor in DOCTORS.items():
        doctor_without_title = doctor_key.replace("dr. ", "").replace("dr ", "")
        if doctor_key in lower_message or doctor_without_title in lower_message:
            return doctor["name"], doctor["department"]

    if "raj sharma" in lower_message:
        return "Dr. Raj Sharma", "Cardiology"

    if department == "Cardiology":
        return "Dr. Raj Sharma", department

    return "", department


def _parse_time(message, department):
    lower_message = message.lower()
    if "any" in lower_message or "current" in lower_message or "available" in lower_message:
        return DEPARTMENT_SCHEDULES.get(department, {}).get("time", "10:00")

    time_match = re.search(r"\b(\d{1,2})(?::(\d{2}))?\s*(am|pm)?\b", lower_message)
    if not time_match:
        return DEPARTMENT_SCHEDULES.get(department, {}).get("time", "10:00")

    hour = int(time_match.group(1))
    minute = int(time_match.group(2) or 0)
    meridian = time_match.group(3)

    if meridian == "pm" and hour != 12:
        hour += 12
    elif meridian == "am" and hour == 12:
        hour = 0

    if hour > 23 or minute > 59:
        return DEPARTMENT_SCHEDULES.get(department, {}).get("time", "10:00")

    return f"{hour:02d}:{minute:02d}"


def _next_available_date(department, requested_date=None):
    schedule = DEPARTMENT_SCHEDULES.get(department)
    if not schedule:
        return requested_date or date.today()

    candidate = requested_date or date.today()
    for _ in range(14):
        if candidate.weekday() in schedule["days"]:
            return candidate
        candidate += timedelta(days=1)

    return requested_date or date.today()


def _parse_date(message, department):
    lower_message = message.lower()
    iso_date = re.search(r"\b(\d{4}-\d{2}-\d{2})\b", lower_message)

    if iso_date:
        try:
            requested_date = datetime.strptime(iso_date.group(1), "%Y-%m-%d").date()
            return _next_available_date(department, requested_date)
        except ValueError:
            pass

    if "tomorrow" in lower_message:
        return _next_available_date(department, date.today() + timedelta(days=1))

    if "today" in lower_message:
        return _next_available_date(department, date.today())

    for weekday_name, weekday in WEEKDAYS.items():
        if weekday_name in lower_message:
            candidate = date.today()
            days_until = (weekday - candidate.weekday()) % 7
            if days_until == 0:
                days_until = 7
            return _next_available_date(department, candidate + timedelta(days=days_until))

    return _next_available_date(department)


def _save_pending_appointment(department="", doctor_name=""):
    session["pending_appointment"] = {
        "department": department,
        "doctor_name": doctor_name,
    }


def _clear_pending_appointment():
    session.pop("pending_appointment", None)


def _format_last_appointment():
    appointment = session.get("last_appointment")
    if not appointment:
        return "I do not see a confirmed appointment in this chat session yet. Please ask me to book one first."

    return (
        "Yes, your latest appointment request is confirmed/captured.\n"
        f"Patient: {appointment['patient_name']}\n"
        f"Department: {appointment['department']}\n"
        f"Doctor: {appointment['doctor_name']}\n"
        f"Date: {appointment['appointment_date']}\n"
        f"Time: {appointment['appointment_time']}"
    )


def _handle_chat_appointment(message):
    pending = session.get("pending_appointment") or {}

    if _looks_like_confirmation_question(message):
        return _format_last_appointment()

    if not _looks_like_booking_request(message) and not pending:
        return None

    department = _find_department(message) or pending.get("department", "")
    doctor_name, doctor_department = _find_doctor(message, department)

    if doctor_name:
        department = doctor_department
    else:
        doctor_name = pending.get("doctor_name", "")

    if not department:
        _save_pending_appointment(doctor_name=doctor_name)
        return (
            "Which department should I book the appointment for? "
            "Available departments are Cardiology, Orthopedics, Pediatrics, Neurology, and Dermatology."
        )

    if not doctor_name:
        _save_pending_appointment(department=department)
        return f"Which doctor should I book in {department}? You can also say any available doctor."

    if not _has_date_or_time(message) and not pending.get("ready_for_time"):
        session["pending_appointment"] = {
            "department": department,
            "doctor_name": doctor_name,
            "ready_for_time": True,
        }
        return f"Which day and time should I book with {doctor_name} in {department}? You can say Wednesday any time."

    patient = session.get("patient")
    if not patient:
        _save_pending_appointment(department=department, doctor_name=doctor_name)
        return "Please login first, then I can book appointments using your saved patient details. Open /login to continue."

    appointment_date = _parse_date(message, department)
    appointment_time = _parse_time(message, department)

    try:
        create_appointment(
            patient["name"],
            patient["phone"],
            department,
            doctor_name,
            appointment_date.isoformat(),
            appointment_time,
        )
        saved_note = "Appointment booked successfully and saved in the database."
    except Error:
        saved_note = "Appointment request captured for demo mode. MySQL is not connected, so it was not permanently saved."

    appointment = {
        "patient_name": patient["name"],
        "department": department,
        "doctor_name": doctor_name,
        "appointment_date": appointment_date.isoformat(),
        "appointment_time": appointment_time,
    }
    session["last_appointment"] = appointment
    _clear_pending_appointment()

    return (
        f"{saved_note}\n"
        f"Patient: {patient['name']}\n"
        f"Department: {department}\n"
        f"Doctor: {doctor_name}\n"
        f"Date: {appointment_date.isoformat()}\n"
        f"Time: {appointment_time}"
    )


@chatbot_bp.route('/chat', methods=['POST'])
def chat():

    try:

        data = request.get_json()

        user_message = data['message']

        bot_reply = _handle_chat_appointment(user_message)

        if bot_reply:
            save_chat(user_message, bot_reply)
        else:
            bot_reply = get_chatbot_response(user_message)

        return jsonify({
            "reply": bot_reply
        })

    except Exception as e:

        return jsonify({
            "reply": f"Error: {str(e)}"
        })


@chatbot_bp.route("/upload-pdf", methods=["POST"])
def upload_pdf():
    if "pdf" not in request.files:
        return jsonify({"success": False, "message": "No PDF file uploaded."}), 400

    file = request.files["pdf"]

    if not file.filename:
        return jsonify({"success": False, "message": "Please choose a PDF file."}), 400

    if not file.filename.lower().endswith(".pdf"):
        return jsonify({"success": False, "message": "Only PDF files are supported."}), 400

    safe_name = os.path.basename(file.filename)
    save_path = os.path.join(current_app.config["PDF_FOLDER"], safe_name)
    file.save(save_path)

    try:
        extracted_text = read_pdf(save_path)
    except Exception as e:
        return jsonify({"success": False, "message": f"PDF uploaded but could not be read: {str(e)}"}), 400

    return jsonify(
        {
            "success": True,
            "message": f"{safe_name} uploaded and indexed.",
            "characters": len(extracted_text),
        }
    )
