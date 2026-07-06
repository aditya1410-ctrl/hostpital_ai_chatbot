from mysql.connector import Error

from flask import Blueprint, jsonify, request

from database import create_patient


patient_bp = Blueprint("patient", __name__, url_prefix="/patients")


@patient_bp.route("", methods=["POST"])
def register_patient():
    data = request.get_json() or {}
    name = data.get("name", "").strip()
    phone = data.get("phone", "").strip()
    email = data.get("email", "").strip()
    notes = data.get("notes", "").strip()

    if not name or not phone:
        return jsonify({"success": False, "message": "Patient name and phone are required."}), 400

    try:
        create_patient(name, phone, email, notes)
    except Error:
        return jsonify(
            {
                "success": True,
                "message": "Patient details captured for demo mode. Connect MySQL to save them permanently.",
            }
        )

    return jsonify({"success": True, "message": "Patient registered successfully."})
