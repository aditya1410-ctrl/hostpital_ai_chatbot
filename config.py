import os


def _load_env_file(path=".env"):
    if not os.path.exists(path):
        return

    with open(path) as env_file:
        for line in env_file:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue

            key, value = line.split("=", 1)
            os.environ[key.strip()] = value.strip().strip('"').strip("'")


_load_env_file()

SECRET_KEY = os.getenv("SECRET_KEY", "hospital-dev-secret")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")

MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
MYSQL_USER = os.getenv("MYSQL_USER", "root")
MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "aditya2005")
MYSQL_DATABASE = os.getenv("MYSQL_DATABASE", "hospital_chatbot")

UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "uploads")
PDF_FOLDER = os.getenv("PDF_FOLDER", "pdfs")
