import os
import sys
import json
import uuid
import logging
import signal
import bleach
from functools import wraps
from time import time
from datetime import datetime, timezone, timedelta
from flask import Flask, request, jsonify, render_template, send_file, g
from flask_cors import CORS
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from werkzeug.utils import secure_filename
from config import Config
from agent.data_loader import DataLoader
from agent.data_engine import DataEngine
from agent.validator import Validator, OutputFormatter
from agent.llm_client import LLMClient

Config.validate()

# Structured logging
logging.basicConfig(
    level=getattr(logging, Config.LOG_LEVEL, logging.INFO),
    format="%(asctime)s | %(levelname)-8s | %(name)s:%(lineno)d | %(message)s",
    datefmt="%Y-%m-%dT%H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("app.log"),
    ],
)
logger = logging.getLogger("datasorter")

# App setup
app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": Config.CORS_ORIGINS if Config.CORS_ORIGINS != "*" else "*"}})
app.config["UPLOAD_FOLDER"] = "uploads"
app.config["EXPORT_FOLDER"] = "exports"
app.config["MAX_CONTENT_LENGTH"] = Config.MAX_UPLOAD_BYTES
app.config["SECRET_KEY"] = Config.SECRET_KEY
app.config["DEBUG"] = False

# Rate limiting
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=[f"{Config.RATE_LIMIT_RPM} per minute"],
    storage_uri="memory://",
)

ALLOWED_EXTENSIONS = {"csv", "xlsx", "xls", "json", "tsv"}
MAX_SESSIONS = int(os.getenv("MAX_SESSIONS", "1000"))
SESSION_TTL = timedelta(minutes=Config.SESSION_TTL_MINUTES)

os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
os.makedirs(app.config["EXPORT_FOLDER"], exist_ok=True)

sessions = {}


def cleanup_sessions():
    now = datetime.now()
    expired = [sid for sid, s in sessions.items() if now - s.get("created", now) > SESSION_TTL]
    for sid in expired:
        sessions.pop(sid, None)
    if expired:
        logger.info(f"Cleaned up {len(expired)} expired sessions")


def sanitize_input(text):
    return bleach.clean(str(text), tags=[], attributes={}, strip=True)


def require_json(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        data = request.get_json(silent=True)
        if not data:
            return jsonify({"error": "Invalid JSON request"}), 400
        g.request_data = data
        return f(*args, **kwargs)
    return decorated


def require_session(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        session_id = g.request_data.get("session_id")
        if not session_id:
            return jsonify({"error": "No session ID"}), 400
        if session_id not in sessions:
            return jsonify({"error": "Session expired or invalid"}), 401
        g.session = sessions[session_id]
        g.session_id = session_id
        return f(*args, **kwargs)
    return decorated


def require_data(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not g.session.get("engine"):
            return jsonify({"error": "No data loaded"}), 400
        return f(*args, **kwargs)
    return decorated


@app.before_request
def before_req():
    g.start_time = time()
    g.request_id = str(uuid.uuid4())[:8]
    cleanup_sessions()


@app.after_request
def after_req(response):
    if hasattr(g, "start_time"):
        elapsed = time() - g.start_time
        logger.info(f"[{g.get('request_id', '-')}] {request.method} {request.path} {response.status_code} {elapsed:.3f}s")
    response.headers["X-Request-ID"] = g.get("request_id", "")
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    return response


@app.errorhandler(400)
def bad_request(e):
    return jsonify({"error": "Bad request"}), 400


@app.errorhandler(404)
def not_found(e):
    return jsonify({"error": "Endpoint not found"}), 404


@app.errorhandler(429)
def ratelimit_handler(e):
    return jsonify({"error": "Rate limit exceeded. Try again later."}), 429


@app.errorhandler(500)
def server_error(e):
    logger.error(f"[{g.get('request_id', '-')}] Internal server error: {e}")
    return jsonify({"error": "Internal server error. Please try again later."}), 500


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def get_session(session_id):
    if len(sessions) >= MAX_SESSIONS:
        cleanup_sessions()
    if session_id not in sessions:
        sessions[session_id] = {
            "loader": DataLoader(),
            "engine": None,
            "data": None,
            "source": "",
            "clarifications": [None, None, None],
            "clarification_step": 0,
            "last_result": None,
            "llm": LLMClient(),
            "chat_history": [],
            "created": datetime.now(),
        }
    return sessions[session_id]


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/health")
def health():
    return jsonify({
        "status": "healthy",
        "sessions": len(sessions),
        "uptime": datetime.now().isoformat(),
    })


@app.route("/api/session/new", methods=["POST"])
@limiter.limit("20 per minute")
def new_session():
    if len(sessions) >= MAX_SESSIONS:
        cleanup_sessions()
    session_id = str(uuid.uuid4())
    get_session(session_id)
    logger.info(f"[{g.get('request_id', '-')}] New session: {session_id}")
    return jsonify({"session_id": session_id})


@app.route("/api/upload", methods=["POST"])
@limiter.limit("10 per minute")
def upload_file():
    session_id = request.form.get("session_id")
    if not session_id:
        return jsonify({"error": "No session ID"}), 400

    session = get_session(session_id)

    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    if not allowed_file(file.filename):
        return jsonify({"error": f"Unsupported file type. Allowed: {', '.join(ALLOWED_EXTENSIONS)}"}), 400

    filename = secure_filename(file.filename)
    filepath = os.path.join(app.config["UPLOAD_FOLDER"], f"{session_id}_{filename}")
    file.save(filepath)

    try:
        data = session["loader"].load(filepath)
        session["data"] = data
        session["engine"] = DataEngine(data)
        session["source"] = filename
        session["clarification_step"] = 0
        session["clarifications"] = [None, None, None]
        logger.info(f"[{g.get('request_id', '-')}] File loaded: {filename} ({len(data)} rows)")
        return jsonify({
            "success": True,
            "filename": filename,
            "rows": len(data),
            "columns": len(data.columns),
            "column_names": list(data.columns),
        })
    except Exception as e:
        logger.error(f"[{g.get('request_id', '-')}] Upload failed: {e}")
        return jsonify({"error": "Failed to process file. Ensure it is a valid CSV, Excel, or JSON file."}), 400


@app.route("/api/clarify", methods=["POST"])
@require_json
@require_session
@limiter.limit("30 per minute")
def clarify():
    answer = sanitize_input(g.request_data.get("answer", "").strip())
    session = g.session

    if not answer:
        return jsonify({"error": "Answer required"}), 400

    validator = Validator()
    valid, reason = validator.validate_request(answer)
    if not valid:
        return jsonify({"error": reason}), 400

    step = session["clarification_step"]
    if step >= 3:
        return jsonify({"error": "Clarifications already complete"}), 400

    session["clarifications"][step] = answer
    session["clarification_step"] += 1
    logger.info(f"[{g.get('request_id', '-')}] Clarification {step}/3 completed")
    return jsonify({
        "step": session["clarification_step"],
        "done": session["clarification_step"] >= 3,
    })


@app.route("/api/sort", methods=["POST"])
@require_json
@require_session
@require_data
@limiter.limit("30 per minute")
def sort_data():
    columns = g.request_data.get("columns", [])
    ascending = g.request_data.get("ascending", True)
    session = g.session

    try:
        validator = Validator()
        valid, reason = validator.validate_columns(columns, session["loader"].get_columns())
        if not valid:
            return jsonify({"error": reason}), 400

        result = session["engine"].sort(columns, ascending)
        session["last_result"] = result
        return jsonify({
            "success": True,
            "data": result.to_dict(orient="records"),
            "columns": list(result.columns),
            "count": len(result),
        })
    except Exception as e:
        logger.error(f"[{g.get('request_id', '-')}] Sort failed: {e}")
        return jsonify({"error": "Operation failed. Please try again."}), 500


@app.route("/api/search", methods=["POST"])
@require_json
@require_session
@require_data
@limiter.limit("30 per minute")
def search_data():
    column = g.request_data.get("column")
    search_type = g.request_data.get("type", "contains")
    value = g.request_data.get("value")
    min_val = g.request_data.get("min_val")
    max_val = g.request_data.get("max_val")
    session = g.session

    try:
        validator = Validator()
        valid, reason = validator.validate_columns([column], session["loader"].get_columns())
        if not valid:
            return jsonify({"error": reason}), 400

        if search_type == "contains":
            result = session["engine"].search_contains(column, str(value) if value is not None else "")
        elif search_type == "exact":
            result = session["engine"].search_exact(column, value)
        elif search_type == "regex":
            result = session["engine"].search_regex(column, str(value) if value else "")
        elif search_type == "range":
            result = session["engine"].search_range(
                column,
                float(min_val) if min_val is not None else None,
                float(max_val) if max_val is not None else None,
            )
        else:
            return jsonify({"error": "Unknown search type"}), 400

        session["last_result"] = result
        return jsonify({
            "success": True,
            "data": result.to_dict(orient="records"),
            "columns": list(result.columns),
            "count": len(result),
        })
    except Exception as e:
        logger.error(f"[{g.get('request_id', '-')}] Search failed: {e}")
        return jsonify({"error": "Operation failed. Please try again."}), 500


@app.route("/api/filter", methods=["POST"])
@require_json
@require_session
@require_data
@limiter.limit("30 per minute")
def filter_data():
    conditions = g.request_data.get("conditions", [])
    session = g.session

    try:
        validator = Validator()
        for cond in conditions:
            valid, reason = validator.validate_columns([cond["column"]], session["loader"].get_columns())
            if not valid:
                return jsonify({"error": reason}), 400

        result = session["engine"].filter_multi(conditions)
        session["last_result"] = result
        return jsonify({
            "success": True,
            "data": result.to_dict(orient="records"),
            "columns": list(result.columns),
            "count": len(result),
        })
    except Exception as e:
        logger.error(f"[{g.get('request_id', '-')}] Filter failed: {e}")
        return jsonify({"error": "Operation failed. Please try again."}), 500


@app.route("/api/schema", methods=["POST"])
@require_json
@require_session
@require_data
@limiter.limit("30 per minute")
def schema():
    session = g.session
    return jsonify({
        "success": True,
        "schema": session["loader"].get_schema(),
        "columns": session["loader"].get_columns(),
        "row_count": session["loader"].get_row_count(),
    })


@app.route("/api/sample", methods=["POST"])
@require_json
@require_session
@require_data
@limiter.limit("30 per minute")
def sample():
    n = g.request_data.get("n", 10)
    result = g.session["engine"].get_sample(n)
    return jsonify({
        "success": True,
        "data": result.to_dict(orient="records"),
        "columns": list(result.columns),
        "count": len(result),
    })


@app.route("/api/export", methods=["POST"])
@require_json
@require_session
@limiter.limit("10 per minute")
def export_data():
    session = g.session
    if session["last_result"] is None:
        return jsonify({"error": "No results to export"}), 400

    fmt = g.request_data.get("format", "csv").lower()
    ext_map = {"csv": ".csv", "xlsx": ".xlsx", "json": ".json"}
    if fmt not in ext_map:
        return jsonify({"error": "Unsupported format"}), 400

    filename = f"datasorter_{datetime.now().strftime('%Y%m%d_%H%M%S')}{ext_map[fmt]}"
    filepath = os.path.join(app.config["EXPORT_FOLDER"], f"{g.session_id}_{filename}")

    try:
        OutputFormatter.export_to_file(session["last_result"], filepath, fmt)
        download_name = filename
        resp = send_file(filepath, as_attachment=True, download_name=download_name, mimetype='application/octet-stream')
        resp.headers['Content-Disposition'] = f'attachment; filename="{filename}"'
        return resp
    except Exception as e:
        logger.error(f"[{g.get('request_id', '-')}] Export failed: {e}")
        return jsonify({"error": str(e)}), 400


@app.route("/api/chat", methods=["POST"])
@require_json
@require_session
@require_data
@limiter.limit("20 per minute")
def chat():
    session = g.session
    user_input = sanitize_input(g.request_data.get("message", "").strip())

    if not user_input:
        return jsonify({"error": "Message required"}), 400

    if not g.request_data.get("clarifications_done", False):
        return jsonify({"error": "Complete clarifying questions first"}), 400

    validator = Validator()
    valid, reason = validator.validate_request(user_input)
    if not valid:
        return jsonify({"type": "invalid", "response": reason})

    columns = session["loader"].get_columns()
    operation = session["llm"].parse_operation(
        user_input,
        columns,
        session["clarifications"],
    )

    op_type = operation.get("type", "invalid")
    response = operation.get("response", "")
    params = operation.get("params", {})

    result_data = None
    result_count = None
    result_columns = None

    try:
        if op_type == "sort":
            cols = params.get("columns", [])
            asc = params.get("ascending", True)
            valid, reason = validator.validate_columns(cols, columns)
            if not valid:
                return jsonify({"type": "invalid", "response": reason})
            result = session["engine"].sort(cols, asc)
            session["last_result"] = result
            result_data = result.to_dict(orient="records")
            result_columns = list(result.columns)
            result_count = len(result)

        elif op_type == "search":
            col = params.get("column")
            search_type = params.get("type", "contains")
            value = params.get("value")
            valid, reason = validator.validate_columns([col], columns)
            if not valid:
                return jsonify({"type": "invalid", "response": reason})
            if search_type == "contains":
                result = session["engine"].search_contains(col, str(value) if value else "")
            elif search_type == "exact":
                result = session["engine"].search_exact(col, value)
            elif search_type == "regex":
                result = session["engine"].search_regex(col, str(value) if value else "")
            elif search_type == "range":
                result = session["engine"].search_range(
                    col,
                    float(params["min_val"]) if params.get("min_val") is not None else None,
                    float(params["max_val"]) if params.get("max_val") is not None else None,
                )
            else:
                return jsonify({"type": "invalid", "response": "Unknown search type"})
            session["last_result"] = result
            result_data = result.to_dict(orient="records")
            result_columns = list(result.columns)
            result_count = len(result)

        elif op_type == "filter":
            conditions = params.get("conditions", [])
            for cond in conditions:
                valid, reason = validator.validate_columns([cond["column"]], columns)
                if not valid:
                    return jsonify({"type": "invalid", "response": reason})
            result = session["engine"].filter_multi(conditions)
            session["last_result"] = result
            result_data = result.to_dict(orient="records")
            result_columns = list(result.columns)
            result_count = len(result)

        elif op_type == "schema":
            schema = session["loader"].get_schema()
            return jsonify({
                "type": "schema",
                "response": response,
                "schema": schema,
                "columns": columns,
                "row_count": len(session["data"]),
            })

        elif op_type == "sample":
            n = params.get("n", 10)
            result = session["engine"].get_sample(n)
            result_data = result.to_dict(orient="records")
            result_columns = list(result.columns)
            result_count = len(result)

        elif op_type == "list":
            result = session["engine"].list_columns()
            result_data = result.to_dict(orient="records")
            result_columns = list(result.columns)
            result_count = len(result)

        elif op_type == "export":
            if session["last_result"] is None:
                return jsonify({"type": "invalid", "response": "No results to export yet"})
            return jsonify({"type": "export", "response": response, "ready": True})

        elif op_type == "invalid":
            return jsonify({"type": "invalid", "response": response or "Outside operational scope."})

        else:
            return jsonify({"type": "invalid", "response": "Unsupported operation."})

    except Exception as e:
        logger.error(f"[{g.get('request_id', '-')}] Chat operation failed: {e}")
        return jsonify({"type": "invalid", "response": "Operation failed. Please try again."})

    return jsonify({
        "type": op_type,
        "response": response,
        "data": result_data,
        "columns": result_columns,
        "count": result_count,
    })


def shutdown(sig, frame):
    logger.info("Shutting down gracefully...")
    sessions.clear()
    sys.exit(0)


signal.signal(signal.SIGTERM, shutdown)
signal.signal(signal.SIGINT, shutdown)


if __name__ == "__main__":
    logger.info(f"Starting Data Sorter Agent on port 5000")
    app.run(debug=False, host="0.0.0.0", port=5000)
