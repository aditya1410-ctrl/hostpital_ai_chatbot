from config import GEMINI_API_KEY, GEMINI_MODEL, PDF_FOLDER
from database import save_chat
from models.pdf_reader import read_all_pdfs

try:
    import google.generativeai as genai
except ImportError:
    genai = None

HOSPITAL_PROFILE = {
    "name": "Smart Hospital",
    "address": "Smart Hospital, Main Road, Near City Center, New Delhi, India.",
    "emergency": "+91-9876543210",
    "ambulance": "+91-9876543211",
    "billing": "+91-9876543212",
    "opd": "Monday to Saturday, 9:00 AM to 6:00 PM",
    "visiting": "General wards: 4:00 PM to 7:00 PM. ICU visits require approval.",
    "emergency_location": "The emergency department is on the ground floor near the main entrance.",
}

DEPARTMENTS = {
    "cardiology": "Cardiology OPD is available Monday to Friday, 10:00 AM to 4:00 PM.",
    "orthopedics": "Orthopedics OPD is available Monday to Saturday, 9:30 AM to 3:30 PM.",
    "pediatrics": "Pediatrics OPD is available daily, 10:00 AM to 5:00 PM.",
    "neurology": "Neurology OPD is available Tuesday, Thursday, and Saturday, 11:00 AM to 3:00 PM.",
    "dermatology": "Dermatology OPD is available Monday, Wednesday, and Friday, 12:00 PM to 4:00 PM.",
}

DOCTORS = {
    "dr. raj sharma": {
        "name": "Dr. Raj Sharma",
        "department": "Cardiology",
        "timing": "Monday to Friday, 10:00 AM to 4:00 PM",
    },
    "dr raj sharma": {
        "name": "Dr. Raj Sharma",
        "department": "Cardiology",
        "timing": "Monday to Friday, 10:00 AM to 4:00 PM",
    },
    "dr. meera sharma": {
        "name": "Dr. Meera Sharma",
        "department": "Cardiology",
        "timing": "Monday to Friday, 10:00 AM to 4:00 PM",
    },
    "dr. arjun rao": {
        "name": "Dr. Arjun Rao",
        "department": "Orthopedics",
        "timing": "Monday to Saturday, 9:30 AM to 3:30 PM",
    },
    "dr. nisha patel": {
        "name": "Dr. Nisha Patel",
        "department": "Pediatrics",
        "timing": "Daily, 10:00 AM to 5:00 PM",
    },
    "dr. kabir khan": {
        "name": "Dr. Kabir Khan",
        "department": "Neurology",
        "timing": "Tuesday, Thursday, and Saturday, 11:00 AM to 3:00 PM",
    },
    "dr. asha verma": {
        "name": "Dr. Asha Verma",
        "department": "Dermatology",
        "timing": "Monday, Wednesday, and Friday, 12:00 PM to 4:00 PM",
    },
}

FLOORS = {
    "cardiology": "Cardiology department is on the 2nd floor.",
    "neurology": "Neurology department is on the 3rd floor.",
    "orthopedics": "Orthopedics department is on the 1st floor.",
    "orthopedic": "Orthopedics department is on the 1st floor.",
    "pediatrics": "Pediatrics department is on the 1st floor.",
    "dermatology": "Dermatology department is on the 2nd floor.",
}

model = None

if GEMINI_API_KEY and genai:
    genai.configure(api_key=GEMINI_API_KEY)
    model = genai.GenerativeModel(GEMINI_MODEL)


def _contains_any(text, phrases):
    return any(phrase in text for phrase in phrases)


def _doctor_lines():
    seen = {}
    for doctor in DOCTORS.values():
        seen[doctor["name"]] = doctor

    return [
        f"- {doctor['name']} ({doctor['department']}): {doctor['timing']}"
        for doctor in seen.values()
    ]


def _department_lines():
    return [f"- {name.title()}: {timing}" for name, timing in DEPARTMENTS.items()]


def _find_rule_based_response(message):
    lower_message = message.lower()

    if _contains_any(lower_message, ["thank", "thanks"]):
        return "You are welcome. I am here if you need help with hospital information or services."

    if _contains_any(lower_message, ["bye", "goodbye", "see you"]):
        return "Goodbye. Take care, and contact the hospital helpline if you need urgent support."

    if _contains_any(lower_message, ["hello", "hi", "hey"]):
        return (
            f"Hello, welcome to {HOSPITAL_PROFILE['name']}. I can help with appointments, "
            "doctor timings, departments, emergency contact, billing, admissions, and hospital FAQs."
        )

    if _contains_any(lower_message, ["who are you", "can you help", "help me"]):
        return (
            f"I am the {HOSPITAL_PROFILE['name']} assistant. I can help with hospital information, "
            "doctors, departments, appointments, emergency services, billing, visiting hours, "
            "admission, discharge, insurance, and basic health guidance."
        )

    if _contains_any(lower_message, ["address", "located", "location", "where is the hospital"]):
        return f"{HOSPITAL_PROFILE['name']} is located at: {HOSPITAL_PROFILE['address']}"

    if _contains_any(lower_message, ["tell me about your hospital", "hospital information", "hospital info", "about hospital"]):
        return (
            f"{HOSPITAL_PROFILE['name']} provides OPD, emergency care, ambulance support, ICU care, "
            "appointments, specialist departments, billing support, admission and discharge help, "
            f"and patient guidance. OPD timings are {HOSPITAL_PROFILE['opd']}"
        )

    if _contains_any(lower_message, ["services", "provide"]):
        return (
            "Our hospital services include OPD consultation, emergency care, ambulance service, ICU, "
            "cardiology, neurology, orthopedics, pediatrics, dermatology, billing, insurance support, "
            "admission, discharge, and health packages."
        )

    emergency_terms = [
        "emergency",
        "ambulance",
        "accident",
        "chest pain",
        "stroke",
        "bleeding",
        "icu",
        "24/7",
        "24 hours",
    ]
    if _contains_any(lower_message, emergency_terms):
        if "icu" in lower_message:
            return "Yes, ICU facilities are available. ICU visits require staff approval and follow ICU patient rules."
        if "location" in lower_message or "where" in lower_message:
            return HOSPITAL_PROFILE["emergency_location"]
        if "ambulance" in lower_message:
            return f"Ambulance service number: {HOSPITAL_PROFILE['ambulance']}."
        if "24/7" in lower_message or "24 hours" in lower_message:
            return "Yes, emergency care is available 24/7."
        return (
            "For emergencies, call the hospital helpline immediately: "
            f"{HOSPITAL_PROFILE['emergency']}. Ambulance support: {HOSPITAL_PROFILE['ambulance']}. "
            "If this is life-threatening, contact local emergency services now."
        )

    if _contains_any(lower_message, ["cancel"]) and "appointment" in lower_message:
        return "To cancel an appointment, contact the appointment desk or share your appointment ID at the reception."

    if "appointment" in lower_message or "book" in lower_message:
        if "online" in lower_message:
            return "Yes, online appointment booking is available from the appointment panel on this page."
        if "timing" in lower_message or "time" in lower_message:
            return f"Appointment booking is available during OPD hours: {HOSPITAL_PROFILE['opd']}"
        return (
            "You can request an appointment from the booking panel on this page. "
            f"OPD hours are {HOSPITAL_PROFILE['opd']}. Please share patient name, phone, "
            "department, preferred doctor, date, and time."
        )

    if _contains_any(lower_message, ["visit", "visiting"]):
        return HOSPITAL_PROFILE["visiting"]

    if "opd" in lower_message or _contains_any(lower_message, ["hospital timing", "hospital timings", "hours"]):
        return f"OPD timings are {HOSPITAL_PROFILE['opd']}. Emergency care is available 24/7."

    for doctor_key, doctor in DOCTORS.items():
        if doctor_key in lower_message:
            return f"{doctor['name']} is in {doctor['department']}. Timing: {doctor['timing']}."

    if _contains_any(lower_message, ["which doctors", "available doctors", "doctor timings", "show doctor", "doctors available"]):
        return "Available doctors:\n" + "\n".join(_doctor_lines())

    if "cardiologist" in lower_message:
        return "The cardiologist is Dr. Raj Sharma / Dr. Meera Sharma. Cardiology OPD is Monday to Friday, 10:00 AM to 4:00 PM."

    if "neurologist" in lower_message:
        return "Neurology is available on Tuesday, Thursday, and Saturday from 11:00 AM to 3:00 PM."

    if _contains_any(lower_message, ["all hospital departments", "show all hospital departments", "departments"]):
        return "Available departments:\n" + "\n".join(_department_lines())

    for department, floor in FLOORS.items():
        if department in lower_message and _contains_any(lower_message, ["where", "floor", "location"]):
            return floor

    for department, timing in DEPARTMENTS.items():
        if department in lower_message:
            return timing

    if "bill" in lower_message or "billing" in lower_message or "payment" in lower_message:
        if "online" in lower_message:
            return "Yes, online payment is available. You can also pay at the billing counter."
        if "status" in lower_message:
            return "To check payment status, please share your patient ID or payment receipt at the billing desk."
        if "contact" in lower_message:
            return f"Billing department contact: {HOSPITAL_PROFILE['billing']}."
        return (
            "Billing support is available at the reception and accounts desk from 9:00 AM to 7:00 PM. "
            "You can pay by cash, card, UPI, or online payment. Please carry your patient ID and receipt."
        )

    if "insurance" in lower_message:
        return "Yes, insurance is accepted. Please carry your insurance card, government ID, and approval documents."

    if "health package" in lower_message or "health packages" in lower_message:
        return "Health packages are available for routine checkups, cardiac screening, diabetes screening, and full body checkups."

    if "admission" in lower_message:
        return (
            "For patient admission, contact the front desk with patient details, doctor recommendation, "
            "government ID, and insurance documents if applicable."
        )

    if "discharge" in lower_message:
        return (
            "For discharge, please complete doctor clearance, billing, pharmacy return if needed, "
            "and collect the discharge summary from the nursing station."
        )

    if _contains_any(lower_message, ["hospital rules", "hospital policy", "visiting guidelines", "icu patient rules", "covid safety"]):
        if "icu" in lower_message:
            return "ICU patient rules: visits require approval, only limited attendants are allowed, and visitors must follow hygiene and safety instructions."
        if "covid" in lower_message:
            return "COVID safety instructions: wear a mask if symptomatic, sanitize hands, avoid crowding, and follow staff guidance in patient areas."
        if "visiting" in lower_message:
            return f"Visiting guidelines: {HOSPITAL_PROFILE['visiting']} Please keep noise low and follow ward staff instructions."
        return (
            "Hospital policy: carry valid ID, follow visiting hours, keep the hospital clean, respect staff instructions, "
            "avoid overcrowding patient areas, and contact reception for official documentation or approvals."
        )

    if "fever" in lower_message and _contains_any(lower_message, ["symptom", "symptoms"]):
        return (
            "Common fever symptoms include high temperature, chills, body ache, headache, weakness, and sweating. "
            "Drink fluids and consult a doctor if fever is high, persistent, or with breathing trouble, rash, confusion, or severe pain."
        )

    if "diabetes" in lower_message:
        return (
            "Diabetes is a condition where blood sugar stays higher than normal because the body cannot make or use insulin properly. "
            "A doctor can confirm it with blood tests and suggest diet, exercise, medicines, or insulin."
        )

    if "headache" in lower_message:
        return (
            "For a mild headache, rest in a quiet place, drink water, avoid skipped meals, and reduce screen strain. "
            "Seek medical help urgently for sudden severe headache, injury, fever, weakness, confusion, or vision changes."
        )

    if "high blood pressure" in lower_message or "hypertension" in lower_message:
        return (
            "High blood pressure can be caused by stress, high salt intake, obesity, smoking, kidney disease, family history, "
            "or other medical conditions. Regular BP checks and doctor guidance are important."
        )

    if "burn" in lower_message or "burns" in lower_message:
        return (
            "First aid for minor burns: cool the area under clean running water for 20 minutes, remove tight items nearby, "
            "cover with clean gauze, and do not apply ice. Seek urgent care for deep, large, chemical, electrical, or face/hand burns."
        )

    return None


def _pdf_context_for(message, max_chars=2500):
    documents = read_all_pdfs(PDF_FOLDER)
    if not documents:
        return ""

    keywords = {word.strip(".,?!:;()[]{}").lower() for word in message.split() if len(word) > 3}
    matches = []

    for document in documents:
        text_lower = document["text"].lower()
        score = sum(1 for keyword in keywords if keyword in text_lower)

        if score:
            matches.append((score, document))

    if not matches:
        return ""

    matches.sort(key=lambda item: item[0], reverse=True)
    selected = matches[0][1]
    return f"Document: {selected['filename']}\n{selected['text'][:max_chars]}"


def _ai_response(user_message):
    if not model:
        return (
            "I can answer hospital service questions right now. To enable full AI responses, "
            "install dependencies, set the GEMINI_API_KEY environment variable, and restart the Flask app."
        )

    context = _pdf_context_for(user_message)
    prompt = f"""
You are a hospital assistant for {HOSPITAL_PROFILE['name']}.
Give helpful, concise, patient-friendly answers.
Do not diagnose. For urgent or severe symptoms, tell the user to contact emergency care.

Hospital details:
- Emergency: {HOSPITAL_PROFILE['emergency']}
- Ambulance: {HOSPITAL_PROFILE['ambulance']}
- OPD: {HOSPITAL_PROFILE['opd']}
- Visiting: {HOSPITAL_PROFILE['visiting']}

PDF context, if relevant:
{context or "No matching PDF context found."}

User question:
{user_message}
"""

    response = model.generate_content(prompt)
    return response.text.strip()


def _ai_error_response(error_text):
    lower_error = error_text.lower()

    if "quota" in lower_error or "429" in lower_error or "rate-limit" in lower_error:
        return (
            "The AI service is connected, but the Gemini API quota for this key has been exceeded. "
            "Please wait and try again later, switch to another Gemini API key, or enable billing/quota "
            "for this Google AI Studio project."
        )

    if "api key" in lower_error or "permission" in lower_error or "unauthorized" in lower_error:
        return (
            "The AI service could not authenticate this Gemini API key. "
            "Please check GEMINI_API_KEY in the .env file and restart the Flask app."
        )

    if "not found" in lower_error or "not supported" in lower_error:
        return (
            f"The configured Gemini model '{GEMINI_MODEL}' is not available for this API key. "
            "Set GEMINI_MODEL in config.py or your environment to a supported model such as "
            "'gemini-2.0-flash', then restart Flask."
        )

    return "I could not reach the AI service right now. Please try again later."


def get_chatbot_response(user_message):
    if not user_message or not user_message.strip():
        return "Please type a message so I can help."

    try:
        reply = _find_rule_based_response(user_message) or _ai_response(user_message)
    except Exception as e:
        reply = _ai_error_response(str(e))

    save_chat(user_message, reply)
    return reply
