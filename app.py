"""
app.py
------
Main Flask application for the AI Customer Support Assistant (RAG chatbot).

Routes:
    GET  /                -> Landing page
    GET  /chatbot          -> Chatbot UI
    POST /api/upload       -> Upload + process a PDF into the FAISS knowledge base
    POST /api/chat         -> Ask a question, get a RAG-generated answer
    GET  /api/documents    -> List all uploaded document names
    GET  /api/history      -> Get the current session's chat history
    POST /api/history/clear-> Clear the current session's chat history
    POST /api/kb/clear     -> Wipe the entire knowledge base (all vectors)
    GET  /api/history/download -> Download chat history as a .txt file

Run locally:
    python app.py
"""

import os
import io
import uuid
from datetime import datetime

from flask import (
    Flask, render_template, request, jsonify, session, send_file
)
from werkzeug.utils import secure_filename
from dotenv import load_dotenv

from utils.pdf_processor import process_pdf
from utils.vectorstore import get_vectorstore
from utils.rag_chain import generate_answer

load_dotenv()  # loads LLM_PROVIDER / OLLAMA_MODEL / GOOGLE_API_KEY from .env

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
ALLOWED_EXTENSIONS = {"pdf"}
MAX_FILE_SIZE_MB = 20

os.makedirs(UPLOAD_DIR, exist_ok=True)

app = Flask(__name__)
app.secret_key = os.environ.get("FLASK_SECRET_KEY", "dev-secret-key-change-in-production")
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_SIZE_MB * 1024 * 1024

# Simple in-memory chat history store, keyed by Flask session id.
# In production this would live in a real database (Postgres, Redis, etc).
CHAT_HISTORY: dict = {}


def _allowed_file(filename: str) -> bool:
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def _get_session_id() -> str:
    if "session_id" not in session:
        session["session_id"] = str(uuid.uuid4())
    return session["session_id"]


# --------------------------------------------------------------------------
# Page routes
# --------------------------------------------------------------------------

@app.route("/")
def index():
    """Landing / marketing page."""
    return render_template("index.html")


@app.route("/chatbot")
def chatbot():
    """Main chatbot application page."""
    return render_template("chatbot.html")


# --------------------------------------------------------------------------
# API routes
# --------------------------------------------------------------------------

@app.route("/api/upload", methods=["POST"])
def upload_document():
    """
    Accept a PDF upload, extract + chunk its text, embed the chunks,
    and add them to the FAISS vector store.
    """
    if "file" not in request.files:
        return jsonify({"success": False, "error": "No file part in the request."}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"success": False, "error": "No file selected."}), 400

    if not _allowed_file(file.filename):
        return jsonify({"success": False, "error": "Only PDF files are supported."}), 400

    filename = secure_filename(file.filename)
    unique_name = f"{uuid.uuid4().hex[:8]}_{filename}"
    save_path = os.path.join(UPLOAD_DIR, unique_name)
    file.save(save_path)

    try:
        chunks = process_pdf(save_path, source_name=filename)
        if not chunks:
            return jsonify({
                "success": False,
                "error": "No extractable text found in this PDF (it may be scanned/image-only)."
            }), 422

        store = get_vectorstore()
        store.add_documents(chunks)

        return jsonify({
            "success": True,
            "message": f"'{filename}' processed successfully.",
            "chunks_added": len(chunks),
            "total_chunks": store.total_chunks,
            "sources": store.list_sources(),
        })
    except Exception as exc:  # noqa: BLE001
        return jsonify({"success": False, "error": f"Failed to process PDF: {exc}"}), 500


@app.route("/api/chat", methods=["POST"])
def chat():
    """
    Accept a user question, run the RAG pipeline, and return the answer.
    Also appends the exchange to the session's chat history.
    """
    data = request.get_json(silent=True) or {}
    question = (data.get("message") or "").strip()

    if not question:
        return jsonify({"success": False, "error": "Message cannot be empty."}), 400

    session_id = _get_session_id()
    CHAT_HISTORY.setdefault(session_id, [])

    result = generate_answer(question)

    timestamp = datetime.utcnow().strftime("%H:%M")
    CHAT_HISTORY[session_id].append({
        "role": "user", "content": question, "timestamp": timestamp
    })
    CHAT_HISTORY[session_id].append({
        "role": "assistant", "content": result["answer"],
        "sources": result["sources"], "timestamp": timestamp
    })

    return jsonify({
        "success": True,
        "answer": result["answer"],
        "sources": result["sources"],
        "timestamp": timestamp,
    })


@app.route("/api/documents", methods=["GET"])
def list_documents():
    """Return the list of documents currently indexed in the knowledge base."""
    store = get_vectorstore()
    return jsonify({
        "success": True,
        "sources": store.list_sources(),
        "total_chunks": store.total_chunks,
    })


@app.route("/api/history", methods=["GET"])
def get_history():
    """Return the chat history for the current session."""
    session_id = _get_session_id()
    return jsonify({"success": True, "history": CHAT_HISTORY.get(session_id, [])})


@app.route("/api/history/clear", methods=["POST"])
def clear_history():
    """Clear the chat history for the current session (does not touch the KB)."""
    session_id = _get_session_id()
    CHAT_HISTORY[session_id] = []
    return jsonify({"success": True, "message": "Chat history cleared."})


@app.route("/api/history/download", methods=["GET"])
def download_history():
    """Download the current session's chat history as a plain text file."""
    session_id = _get_session_id()
    history = CHAT_HISTORY.get(session_id, [])

    lines = ["AI Customer Support Assistant - Chat Transcript", "=" * 50, ""]
    for msg in history:
        speaker = "You" if msg["role"] == "user" else "AI Assistant"
        lines.append(f"[{msg['timestamp']}] {speaker}: {msg['content']}")
        lines.append("")

    buffer = io.BytesIO("\n".join(lines).encode("utf-8"))
    buffer.seek(0)
    return send_file(
        buffer,
        mimetype="text/plain",
        as_attachment=True,
        download_name=f"chat-transcript-{datetime.now().strftime('%Y%m%d-%H%M')}.txt",
    )


@app.route("/api/search", methods=["POST"])
def search_documents():
    """
    Fast semantic search inside uploaded documents (no LLM call) — lets users
    jump straight to the relevant passage/source without waiting on generation.
    """
    data = request.get_json(silent=True) or {}
    query = (data.get("query") or "").strip()

    if not query:
        return jsonify({"success": False, "error": "Search query cannot be empty."}), 400

    store = get_vectorstore()
    results = store.similarity_search(query, top_k=6)

    matches = [
        {"text": chunk["text"], "source": chunk["source"], "score": round(score, 3)}
        for chunk, score in results
    ]
    return jsonify({"success": True, "matches": matches})


@app.route("/api/kb/clear", methods=["POST"])
def clear_knowledge_base():
    """Wipe the entire FAISS knowledge base - all uploaded documents removed."""
    store = get_vectorstore()
    store.clear()
    return jsonify({"success": True, "message": "Knowledge base cleared."})


@app.errorhandler(413)
def file_too_large(_error):
    return jsonify({
        "success": False,
        "error": f"File is too large. Maximum size is {MAX_FILE_SIZE_MB}MB."
    }), 413


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
