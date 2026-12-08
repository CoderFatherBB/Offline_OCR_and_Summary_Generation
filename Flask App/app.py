from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from flask import Flask, request, render_template, jsonify
import json
import xml.etree.ElementTree as ET
import html

app = Flask(__name__)

ALLOWED_EXTENSIONS = {'txt', 'pdf', 'png', 'jpg', 'jpeg', 'gif', 'docx', 'xlsx', 'json', 'xml'}
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

MODEL_NAME = "google/flan-t5-small"


@lru_cache(maxsize=1)
def load_summary_models():
    import spacy
    from transformers import AutoModelForSeq2SeqLM, AutoTokenizer

    return (
        spacy.load("en_core_web_sm"),
        AutoTokenizer.from_pretrained(MODEL_NAME, local_files_only=True),
        AutoModelForSeq2SeqLM.from_pretrained(MODEL_NAME, local_files_only=True, use_safetensors=True),
    )


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def analyze_sentiment(text):
    from textblob import TextBlob

    blob = TextBlob(text)
    sentiment = blob.sentiment
    return sentiment.polarity, sentiment.subjectivity

def clean_text(text):
    text = html.unescape(text)
    text = text.replace('&nbsp;', ' ').replace('&lt;', '<').replace('&gt;', '>')
    return text

def analyze_content_structure(text, nlp):
    doc = nlp(text)
    num_entities = len(doc.ents)
    num_tokens = len(doc)
    num_keywords = sum(1 for token in doc if not token.is_stop)
    num_bullets = text.count('- ') + text.count('* ') + text.count('• ')
    num_arrows = text.count('->') + text.count('=>')

    if num_bullets > 3 or 'list' in text.lower():
        return "bullet points"
    elif num_arrows > 2 or "process" in text.lower() or "steps" in text.lower():
        return "flowchart"
    elif num_entities > 5 and num_tokens and num_keywords / num_tokens < 0.5:
        return "table"
    else:
        return "paragraph"

def clean_summary(summary, style):
    if style == "bullet points":
        cleaned_lines = []
        for line in summary.split(". "):
            line = line.strip().lstrip("1234567890.- ")
            if line:
                cleaned_lines.append(f"- {line}")
        return "\n".join(cleaned_lines)
    elif style == "flowchart":
        cleaned_lines = []
        for line in summary.split(". "):
            line = line.strip().lstrip("1234567890.- ")
            if line:
                cleaned_lines.append(f"-> {line}")
        return "\n".join(cleaned_lines)
    else:
        return summary.replace(". ", ".\n")

def summarize_text(text, context=''):
    text = clean_text(text)
    nlp, tokenizer, model = load_summary_models()
    style = analyze_content_structure(text, nlp)
    combined_input = context + "\n" + text if context else text
    prompt = f"summarize the content as {style}: {combined_input}"

    inputs = tokenizer(prompt, return_tensors="pt", max_length=512, truncation=True)
    summary_ids = model.generate(
        **inputs,
        max_new_tokens=128,
        num_beams=4,
        no_repeat_ngram_size=3,
        early_stopping=True,
    )

    summary = tokenizer.decode(summary_ids[0], skip_special_tokens=True)
    cleaned_summary = clean_summary(summary, style)
    return cleaned_summary

def process_image_with_ocr(file_path):
    from PIL import Image
    import pytesseract

    try:
        with Image.open(file_path) as image:
            return pytesseract.image_to_string(image, lang="eng").strip()
    except Exception as e:
        raise Exception(f"OCR processing failed: {str(e)}")

def process_pdf(file_path):
    import fitz  # PyMuPDF

    try:
        with fitz.open(file_path) as pdf_document:
            return "\n".join(page.get_text() for page in pdf_document).strip()
    except Exception as e:
        raise Exception(f"PDF processing failed: {str(e)}")

def process_docx(file_path):
    from docx import Document

    try:
        doc = Document(file_path)
        text = []
        for paragraph in doc.paragraphs:
            text.append(paragraph.text)
        return "\n".join(text).strip()
    except Exception as e:
        raise Exception(f"DOCX processing failed: {str(e)}")

def process_xlsx(file_path):
    import pandas as pd

    try:
        df = pd.read_excel(file_path, sheet_name=None)
        text = []
        for sheet_name, sheet_data in df.items():
            text.append(f"Sheet: {sheet_name}\n")
            text.append(sheet_data.to_string(index=False))
        return "\n\n".join(text).strip()
    except Exception as e:
        raise Exception(f"XLSX processing failed: {str(e)}")

def process_json(file_path):
    with open(file_path, encoding="utf-8") as file:
        data = json.load(file)

    def extract_text_from_json(data, text=""):
        if isinstance(data, dict):
            for value in data.values():
                text = extract_text_from_json(value, text)
        elif isinstance(data, list):
            for item in data:
                text = extract_text_from_json(item, text)
        elif isinstance(data, str):
            text += data + " "
        return text

    extracted_text = extract_text_from_json(data)
    return extracted_text

def process_xml(file_path):
    return "".join(ET.parse(file_path).getroot().itertext())


def process_ocr_to_general_structure(ocr_text):
    """ A generalized approach to extract key-value pairs from OCR text. """
    lines = ocr_text.split('\n')
    structured_data = {}

    current_key = None
    for line in lines:
        line = line.strip()
        if ':' in line:
            key, value = line.split(':', 1)
            current_key = key.strip()
            structured_data[current_key] = value.strip()
        else:
            if current_key:
                structured_data[current_key] += f' {line.strip()}'
            else:
                # If no key is established, we skip the line
                continue

    return json.dumps(structured_data, indent=4)

@app.errorhandler(413)
def upload_too_large(_error):
    return jsonify({"error": "The upload exceeds the 16 MiB request limit."}), 413


@app.route('/')
def index():
    return render_template('index.html')

@app.route('/process', methods=['POST'])
def process_file():
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400

    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400

    if file and allowed_file(file.filename):
        file_type = file.filename.rsplit(".", 1)[1].lower()
        try:
            with TemporaryDirectory(prefix="offline-ocr-") as upload_dir:
                file_path = Path(upload_dir) / f"document.{file_type}"
                file.save(file_path)
                if file_type in ['png', 'jpg', 'jpeg', 'gif']:
                    extracted_text = process_image_with_ocr(file_path)
                elif file_type == 'pdf':
                    extracted_text = process_pdf(file_path)
                elif file_type == 'docx':
                    extracted_text = process_docx(file_path)
                elif file_type == 'xlsx':
                    extracted_text = process_xlsx(file_path)
                elif file_type == 'json':
                    extracted_text = process_json(file_path)
                elif file_type == 'xml':
                    extracted_text = process_xml(file_path)
                else:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        extracted_text = f.read()

                return jsonify({
                    'extracted_text': extracted_text,
                    'structured_json': process_ocr_to_general_structure(extracted_text),
                    'file_type': file_type
                })
        except Exception:
            app.logger.exception("Document processing failed")
            return jsonify({"error": "Could not read this document. Check the file format and required dependencies."}), 422

    return jsonify({'error': 'File type not allowed'}), 400

@app.route('/summarize', methods=['POST'])
def summarize():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({"error": "Expected a JSON object."}), 400
    ocr_text = data.get("ocr_text", "")
    context = data.get("context", "")
    if not isinstance(ocr_text, str) or not ocr_text.strip() or not isinstance(context, str):
        return jsonify({"error": "Provide text to summarize and optional text context."}), 400

    try:
        summary = summarize_text(ocr_text, context)
        polarity, subjectivity = analyze_sentiment(ocr_text)
        return jsonify(summary=summary, polarity=polarity, subjectivity=subjectivity)
    except OSError:
        app.logger.exception("Could not load summarization models")
        return jsonify({"error": "Summarization models are unavailable. Follow the README model setup."}), 503
    except Exception:
        app.logger.exception("Summarization failed")
        return jsonify({"error": "Could not generate a summary."}), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", debug=False)
