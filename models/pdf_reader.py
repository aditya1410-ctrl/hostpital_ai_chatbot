try:
    import PyPDF2
except ImportError:
    PyPDF2 = None


def read_pdf(pdf_path):
    if not PyPDF2:
        raise RuntimeError("PyPDF2 is not installed. Run pip install -r requirements.txt.")

    text = ""

    with open(pdf_path, "rb") as file:
        reader = PyPDF2.PdfReader(file)

        for page in reader.pages:
            page_text = page.extract_text() or ""
            text += page_text + "\n"

    return text.strip()


def read_all_pdfs(folder_path):
    import os

    documents = []

    if not os.path.isdir(folder_path):
        return documents

    for filename in sorted(os.listdir(folder_path)):
        if not filename.lower().endswith(".pdf"):
            continue

        path = os.path.join(folder_path, filename)

        try:
            text = read_pdf(path)
        except Exception:
            text = ""

        if text:
            documents.append({"filename": filename, "text": text})

    return documents
