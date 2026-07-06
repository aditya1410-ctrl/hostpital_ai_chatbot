from mysql.connector import Error

from flask import Blueprint, jsonify, request, session

from database import create_appointment, list_doctors


appointment_bp = Blueprint("appointment", __name__, url_prefix="/appointments")


@appointment_bp.route("", methods=["POST"])
def book_appointment():
    data = request.get_json() or {}
    patient = session.get("patient") or {}
    patient_name = patient.get("name") or data.get("patient_name", "").strip()
    phone = patient.get("phone") or data.get("phone", "").strip()

    required_fields = [
        "department",
        "doctor_name",
        "appointment_date",
        "appointment_time",
    ]
    missing = [field for field in required_fields if not data.get(field)]
    if not patient_name:
        missing.append("patient_name")
    if not phone:
        missing.append("phone")

    if missing:
        return jsonify({"success": False, "message": f"Missing fields: {', '.join(missing)}"}), 400

    try:
        create_appointment(
            patient_name,
            phone,
            data["department"],
            data["doctor_name"],
            data["appointment_date"],
            data["appointment_time"],
        )
    except Error:
        return jsonify(
            {
                "success": True,
                "message": (
                    "Appointment request captured for demo mode. Connect MySQL to save it permanently."
                ),
            }
        )

    return jsonify({"success": True, "message": "Appointment booked successfully."})


@appointment_bp.route("/doctors", methods=["GET"])
def doctors():
    fallback_doctors = [
        {
            "name": "Dr. Meera Sharma",
            "department": "Cardiology",
            "available_days": "Mon-Fri",
            "opd_time": "10:00 AM - 4:00 PM",
        },
        {
            "name": "Dr. Arjun Rao",
            "department": "Orthopedics",
            "available_days": "Mon-Sat",
            "opd_time": "9:30 AM - 3:30 PM",
        },
        {
            "name": "Dr. Nisha Patel",
            "department": "Pediatrics",
            "available_days": "Daily",
            "opd_time": "10:00 AM - 5:00 PM",
        },
        {
            "name": "Dr. Kabir Khan",
            "department": "Neurology",
            "available_days": "Tue, Thu, Sat",
            "opd_time": "11:00 AM - 3:00 PM",
        },
    ]

    try:
        doctor_rows = list_doctors()
    except Error:
        doctor_rows = fallback_doctors

    return jsonify({"doctors": doctor_rows})
