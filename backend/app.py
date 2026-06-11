"""
Secure AI-Based Accessibility Assistant — Flask Application
Main entry point. Serves frontend and provides API endpoints.
"""

import os
import logging
from flask import Flask, request, jsonify, send_from_directory

from document_reader import extract_text_from_pdf, extract_text_from_image, detect_sections, extract_topics
from form_assistant import get_form_fields, get_form_sections, validate_field
from voice_engine import get_prompt, get_all_prompts
from security_manager import (
    sanitize_filename, is_allowed_file, get_file_extension,
    cleanup_file, cleanup_temp_files, validate_file_size
)
from summarizer import summarize_text, topic_summary, explain_section, detailed_summary
from context_detector import detect_document_type, extract_named_sections, get_document_announcement
from document_qa import answer_question

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------
app = Flask(
    __name__,
    static_folder=os.path.join(os.path.dirname(__file__), "..", "frontend"),
    static_url_path="",
)

UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Routes — Frontend
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return send_from_directory(app.static_folder, "index.html")


# ---------------------------------------------------------------------------
# Routes — API
# ---------------------------------------------------------------------------

@app.route("/upload", methods=["POST"])
def upload_document():
    """
    Accept a PDF or image file, extract text, detect document type,
    extract named sections, and return everything the frontend needs.
    """
    if "file" not in request.files:
        return jsonify({"error": "No file provided."}), 400

    file = request.files["file"]
    if not file.filename:
        return jsonify({"error": "Empty filename."}), 400
    if not is_allowed_file(file.filename):
        return jsonify({"error": "File type not allowed. Please upload a PDF or image."}), 400
    if not validate_file_size(file.stream):
        return jsonify({"error": "File is too large. Maximum size is 10 MB."}), 400

    safe_name = sanitize_filename(file.filename)
    filepath = os.path.join(UPLOAD_DIR, safe_name)

    try:
        file.save(filepath)
        ext = get_file_extension(safe_name)
        text = extract_text_from_pdf(filepath) if ext == "pdf" else extract_text_from_image(filepath)

        sections = detect_sections(text)
        topics = extract_topics(sections)
        summary = topic_summary(sections)

        # --- Context intelligence ---
        doc_type, confidence = detect_document_type(text)
        named_sections = extract_named_sections(text, doc_type, sections)
        announcement = get_document_announcement(doc_type, named_sections)

        return jsonify({
            "text": text,
            "sections": sections,
            "topics": topics,
            "summary": summary,
            "filename": safe_name,
            "doc_type": doc_type,
            "doc_confidence": confidence,
            "named_sections": named_sections,
            "announcement": announcement,
        })

    except Exception as e:
        logger.error(f"Upload error: {e}")
        return jsonify({"error": str(e)}), 500
    finally:
        cleanup_file(filepath)


@app.route("/summarize", methods=["POST"])
def summarize():
    data = request.get_json(silent=True)
    if not data or "text" not in data:
        return jsonify({"error": "No text provided."}), 400
    summary = summarize_text(data["text"], num_sentences=data.get("num_sentences", 3))
    return jsonify({"summary": summary})


@app.route("/explain", methods=["POST"])
def explain():
    data = request.get_json(silent=True)
    if not data or "text" not in data:
        return jsonify({"error": "No text provided."}), 400
    return jsonify({"explanation": explain_section(data["text"])})


@app.route("/summarize/detailed", methods=["POST"])
def summarize_detailed():
    """Returns summary + per-sentence scores for research visualization."""
    data = request.get_json(silent=True)
    if not data or "text" not in data:
        return jsonify({"error": "No text provided."}), 400
    result = detailed_summary(data["text"], num_sentences=data.get("num_sentences", 5))
    return jsonify(result)


@app.route("/qa", methods=["POST"])
def qa():
    """
    Answer a natural language question about the uploaded document.
    Body: { "question": "...", "text": "...", "doc_type": "...", "named_sections": {...} }
    """
    data = request.get_json(silent=True)
    if not data or "question" not in data or "text" not in data:
        return jsonify({"error": "question and text are required."}), 400

    answer = answer_question(
        question=data["question"],
        text=data["text"],
        doc_type=data.get("doc_type", "general"),
        named_sections=data.get("named_sections", {}),
    )
    return jsonify({"answer": answer})


@app.route("/form/fields", methods=["GET"])
def form_fields():
    return jsonify({"fields": get_form_fields()})


@app.route("/form/sections", methods=["GET"])
def form_sections():
    """Return section metadata for progress tracking."""
    return jsonify({"sections": get_form_sections()})


@app.route("/form/validate", methods=["POST"])
def form_validate():
    data = request.get_json(silent=True)
    if not data or "field_id" not in data or "value" not in data:
        return jsonify({"error": "field_id and value are required."}), 400
    return jsonify(validate_field(data["field_id"], data["value"]))


@app.route("/prompts", methods=["GET"])
def prompts():
    return jsonify(get_all_prompts())


# ---------------------------------------------------------------------------
# Periodic cleanup
# ---------------------------------------------------------------------------
_request_count = 0

@app.before_request
def periodic_cleanup():
    global _request_count
    _request_count += 1
    if _request_count % 10 == 0:
        cleanup_temp_files(UPLOAD_DIR, max_age_seconds=300)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    logger.info("Starting Accessibility Assistant on http://127.0.0.1:5001")
    app.run(debug=True, host="127.0.0.1", port=5001)
