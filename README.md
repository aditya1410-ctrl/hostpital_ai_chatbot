# Hospital AI Assistant Chatbot

An AI-powered hospital assistant chatbot built with Flask, JavaScript, MySQL, Google Gemini, and PDF document support. The chatbot can be integrated into a hospital website as a floating support icon, helping patients and visitors get quick answers about appointments, emergency contacts, OPD timings, hospital services, and general healthcare questions.

## Project Structure

```text
hospital-ai-chatbot/
|
|-- app.py
|-- chatbot.py
|-- database.py
|-- config.py
|-- requirements.txt
|-- README.md
|
|-- templates/
|   `-- index.html
|
|-- static/
|   |-- style.css
|   |-- script.js
|   `-- chatbot-icon.png
|
|-- uploads/
|   `-- sample.pdf
|
|-- pdfs/
|   `-- hospital_guidelines.pdf
|
|-- models/
|   `-- pdf_reader.py
|
|-- routes/
|   |-- appointment_routes.py
|   |-- patient_routes.py
|   `-- chatbot_routes.py
|
`-- screenshots/
    `-- chatbot-ui.png
```

## System Concept

The Hospital AI Assistant Chatbot is designed to provide automated communication and smart assistance for patients, doctors, staff, and visitors through a hospital website or mobile application. It combines rule-based chatbot responses with AI-based conversational intelligence using the Google Gemini API.

The chatbot appears as a floating chat icon in the bottom-right corner of the hospital website. When users click the icon, a chat window opens and allows real-time interaction with the hospital support system.

## Main Features

- Floating chatbot icon for website integration
- Rule-based responses for common hospital operations
- Gemini-powered AI replies for natural language questions
- Appointment and emergency support flow
- MySQL database support for hospital data
- PDF knowledge base support for hospital documents
- Chatbot API route using Flask Blueprints
- Responsive frontend using HTML, CSS, and JavaScript

## Technologies Used

| Technology | Purpose |
| --- | --- |
| Python Flask | Backend server and routing |
| HTML/CSS/JavaScript | Frontend chatbot interface |
| MySQL | Patient, doctor, appointment, and chat data |
| Google Gemini API | AI chatbot responses |
| PyPDF2 | PDF text extraction |
| Responsive CSS | Layout and mobile support |

## File Explanation

### `app.py`

Main Flask application file.

Responsibilities:

- Initializes the Flask application
- Registers route blueprints
- Serves the main website page
- Starts the development server

Example:

```python
from flask import Flask, render_template
from routes.chatbot_routes import chatbot_bp

app = Flask(__name__)
app.register_blueprint(chatbot_bp)

@app.route('/')
def home():
    return render_template('index.html')

if __name__ == '__main__':
    app.run(debug=True)
```

### `chatbot.py`

Main chatbot logic file.

Responsibilities:

- Configures the Google Gemini API
- Handles user messages
- Returns predefined rule-based replies
- Sends open-ended questions to Gemini
- Returns AI-generated responses to the backend route

Current model:

```python
model = genai.GenerativeModel(GEMINI_MODEL)
```

### `database.py`

Database connection file.

Responsibilities:

- Connects the application to MySQL
- Provides database cursor access
- Supports patient records, appointments, doctor data, and chat history

Typical connection pattern:

```python
import mysql.connector

db = mysql.connector.connect(
    host="localhost",
    user="root",
    password="",
    database="hospital_chatbot"
)

cursor = db.cursor()
```

### `config.py`

Configuration file.

Responsibilities:

- Stores API keys
- Stores database configuration
- Stores Flask secret key or other environment settings

Example:

```python
GEMINI_API_KEY = "YOUR_API_KEY"
SECRET_KEY = "hospital123"
```

Secrets are loaded from environment variables. Avoid committing real API keys or database passwords.

### `requirements.txt`

Python dependency list.

Current dependencies:

```text
flask
google-generativeai
mysql-connector-python
PyPDF2
```

Install them with:

```bash
pip install -r requirements.txt
```

### `templates/index.html`

Main frontend page.

Responsibilities:

- Displays the hospital website interface
- Shows the floating chatbot icon
- Opens and closes the chatbot window
- Provides the user message input field

### `static/style.css`

Frontend styling file.

Responsibilities:

- Styles the hospital page
- Styles the floating chatbot icon
- Styles the chatbot popup
- Supports responsive layout behavior

### `static/script.js`

Frontend chatbot behavior file.

Responsibilities:

- Opens and closes the chatbot window
- Reads user input
- Sends messages to the Flask `/chat` endpoint
- Receives chatbot replies
- Displays messages in the chat window

Example request:

```javascript
const response = await fetch('/chat', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json'
  },
  body: JSON.stringify({ message })
});
```

### MySQL Database

The app connects directly to the local MySQL server from Python. It automatically creates the `hospital_chatbot` database and these tables when Flask starts:

- `patients`
- `doctors`
- `appointments`
- `chat_history`

The connection settings are in `config.py` and can also be overridden with environment variables:

```bash
export MYSQL_HOST="localhost"
export MYSQL_USER="root"
export MYSQL_PASSWORD="your_mysql_password"
export MYSQL_DATABASE="hospital_chatbot"
```

### `uploads/`

Temporary upload folder.

Responsibilities:

- Stores uploaded PDF files
- Supports document processing workflows

### `pdfs/`

Hospital document folder.

Responsibilities:

- Stores medical guidelines
- Stores hospital policies
- Stores treatment and FAQ documents
- Provides source material for the chatbot knowledge base

### `models/pdf_reader.py`

PDF reading utility.

Responsibilities:

- Reads PDF files
- Extracts text from PDF pages
- Makes PDF content available to the chatbot or AI model

Example:

```python
import PyPDF2

def read_pdf(file):
    text = ""
    reader = PyPDF2.PdfReader(file)

    for page in reader.pages:
        text += page.extract_text()

    return text
```

### `routes/chatbot_routes.py`

Chatbot API route file.

Responsibilities:

- Receives user messages from the frontend
- Calls the chatbot response function
- Returns JSON replies to JavaScript

Current endpoint:

```text
POST /chat
```

Example response:

```json
{
  "reply": "Appointments are available from 9 AM to 6 PM."
}
```

### `routes/appointment_routes.py`

Appointment route module.

Responsibilities:

- Book appointments
- Show doctor schedules
- Manage OPD timings
- Support appointment-related database operations

### `routes/patient_routes.py`

Patient route module.

Responsibilities:

- Patient registration
- Patient records
- Patient history
- Patient-related database operations

### `screenshots/`

Project screenshot folder.

Responsibilities:

- Stores chatbot UI screenshots
- Stores documentation images

## Chatbot Workflow

```text
Patient opens website
        |
Clicks chatbot icon
        |
Types message
        |
JavaScript sends message to Flask
        |
Flask backend receives message
        |
Rule-based or Gemini AI processing
        |
Database or PDF access if needed
        |
Reply generated
        |
Response sent back to frontend
        |
Reply displayed in chat window
```

## Rule-Based Chatbot Module

The rule-based chatbot handles fixed hospital operations such as:

- Appointment booking
- Doctor availability and schedules
- OPD timings
- Emergency contact information
- Hospital department navigation
- Billing and payment support
- Admission and discharge procedures
- Patient support services

## AI-Based Chatbot Module

The AI chatbot module uses Google Gemini for natural language responses, including:

- Medical FAQs
- Disease and symptom information
- Basic health guidance
- Personalized patient interaction
- Hospital service explanations
- General healthcare awareness

Important: AI responses should be treated as general information only. The chatbot should not replace professional medical diagnosis, emergency care, or advice from qualified healthcare providers.

## PDF Knowledge Base

Hospital administrators can store PDF documents such as hospital guidelines, policies, treatment information, and healthcare manuals. The PDF reader extracts text from those documents so the chatbot can use the content as a knowledge source.

## Setup

1. Create and activate a virtual environment.

```bash
python -m venv venv
source venv/bin/activate
```

2. Install dependencies.

```bash
pip install -r requirements.txt
```

3. Configure your Gemini API key with an environment variable.

```bash
export GEMINI_API_KEY="YOUR_API_KEY"
```

4. Start MySQL on your laptop, then run the Flask app. The database and tables are created automatically.

```bash
python app.py
```

5. Open the application.

```text
http://127.0.0.1:5000
```

## Main System Modules

1. Hospital Information System
2. AI Chatbot System
3. Appointment Management
4. PDF Knowledge Base
5. Emergency Assistance
6. Patient Support System
7. Doctor Schedule System
8. Database Management System

## API Endpoints

| Endpoint | Method | Purpose |
| --- | --- | --- |
| `/` | GET | Hospital website and chatbot UI |
| `/chat` | POST | Sends a user message to the chatbot |
| `/appointments` | POST | Books or captures an appointment request |
| `/appointments/doctors` | GET | Returns doctor availability |
| `/patients` | POST | Registers or captures patient details |
| `/upload-pdf` | POST | Uploads a PDF to the hospital knowledge base |

## Future Enhancements

- Voice-enabled AI assistant
- Multilingual support
- WhatsApp chatbot integration
- AI symptom checker
- Medical report summarization
- Emergency alert coordination system
- Video consultation integration
- Smart hospital analytics dashboard
