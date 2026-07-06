import os

from flask import Flask, render_template

from config import PDF_FOLDER, SECRET_KEY, UPLOAD_FOLDER
from database import initialize_database
from routes.appointment_routes import appointment_bp
from routes.auth_routes import auth_bp
from routes.chatbot_routes import chatbot_bp
from routes.patient_routes import patient_bp

app = Flask(__name__)
app.config["SECRET_KEY"] = SECRET_KEY
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["PDF_FOLDER"] = PDF_FOLDER

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
os.makedirs(app.config["PDF_FOLDER"], exist_ok=True)

try:
    initialize_database()
    app.config["DATABASE_READY"] = True
except Exception as error:
    app.config["DATABASE_READY"] = False
    print(f"MySQL connection skipped: {error}")

app.register_blueprint(chatbot_bp)
app.register_blueprint(auth_bp)
app.register_blueprint(appointment_bp)
app.register_blueprint(patient_bp)

@app.route('/')
def home():
    return render_template('index.html')

if __name__ == '__main__':
    app.run(debug=True)
