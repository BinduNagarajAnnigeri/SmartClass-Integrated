import requests
from flask import Blueprint, current_app, jsonify, request

policy_bp = Blueprint("policy", __name__, url_prefix="/api/policy")


@policy_bp.route("/health", methods=["GET"])
def rag_health():
    rag_url = current_app.config["RAG_SERVICE_URL"]
    try:
        resp = requests.get(f"{rag_url}/health", timeout=5)
        return jsonify({"rag_service": "connected", "details": resp.json()}), resp.status_code
    except requests.RequestException as exc:
        return jsonify({"rag_service": "unreachable", "error": str(exc)}), 503


@policy_bp.route("/ask", methods=["POST"])
@policy_bp.route("/query", methods=["POST"])
def ask_policy():
    payload = request.get_json(silent=True) or {}
    rag_url = current_app.config["RAG_SERVICE_URL"]
    timeout = current_app.config["RAG_TIMEOUT_SECONDS"]

    try:
        resp = requests.post(
            f"{rag_url}/policy/ask",
            json=payload,
            timeout=timeout,
        )
        return jsonify(resp.json()), resp.status_code
    except requests.RequestException as exc:
        return jsonify({
            "error": "Failed to reach RAG Policy Assistant",
            "details": str(exc),
        }), 502


@policy_bp.route("/documents", methods=["GET"])
def list_documents():
    rag_url = current_app.config["RAG_SERVICE_URL"]
    try:
        resp = requests.get(f"{rag_url}/policy/documents", timeout=10)
        return jsonify(resp.json()), resp.status_code
    except requests.RequestException as exc:
        return jsonify({"error": str(exc)}), 502
