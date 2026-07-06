import json
from pathlib import Path

from mysql.connector import Error

from flask import Blueprint, jsonify, render_template, request, session
from werkzeug.security import check_password_hash, generate_password_hash

from database import create_patient


auth_bp = Blueprint("auth", __name__)

USER_STORE = Path("data/users.json")


def _load_users():
    if not USER_STORE.exists():
        return {}

    try:
        return json.loads(USER_STORE.read_text())
    except json.JSONDecodeError:
        return {}


def _save_users(users):
    USER_STORE.parent.mkdir(exist_ok=True)
    USER_STORE.write_text(json.dumps(users, indent=2))


def _session_patient(user):
    return {
        "name": user["name"],
        "phone": user["phone"],
        "email": user.get("email", ""),
    }


@auth_bp.route("/login", methods=["GET"])
def login_page():
    return render_template("login.html")


@auth_bp.route("/auth/me", methods=["GET"])
def current_user():
    return jsonify({"authenticated": "patient" in session, "patient": session.get("patient")})


@auth_bp.route("/auth/register", methods=["POST"])
def register():
    data = request.get_json() or {}
    name = data.get("name", "").strip()
    phone = data.get("phone", "").strip()
    email = data.get("email", "").strip()
    password = data.get("password", "").strip()

    if not name or not phone or not password:
        return jsonify({"success": False, "message": "Name, phone, and password are required."}), 400

    if len(password) < 4:
        return jsonify({"success": False, "message": "Password must be at least 4 characters."}), 400

    users = _load_users()
    if phone in users:
        return jsonify({"success": False, "message": "An account already exists for this phone number."}), 409

    user = {
        "name": name,
        "phone": phone,
        "email": email,
        "password_hash": generate_password_hash(password),
    }
    users[phone] = user
    _save_users(users)

    try:
        create_patient(name, phone, email)
    except Error:
        pass

    session["patient"] = _session_patient(user)
    return jsonify({"success": True, "message": "Account created. You are logged in.", "patient": session["patient"]})


@auth_bp.route("/auth/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    phone = data.get("phone", "").strip()
    password = data.get("password", "").strip()

    users = _load_users()
    user = users.get(phone)

    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"success": False, "message": "Invalid phone number or password."}), 401

    session["patient"] = _session_patient(user)
    return jsonify({"success": True, "message": "Logged in successfully.", "patient": session["patient"]})


@auth_bp.route("/auth/logout", methods=["POST"])
def logout():
    session.pop("patient", None)
    return jsonify({"success": True, "message": "Logged out successfully."})
