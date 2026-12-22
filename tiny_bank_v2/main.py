from flask import Blueprint, jsonify

main_bp = Blueprint("main", __name__)

@main_bp.route("/")
def home():
    return "Tiny-Bank API is running!"

@main_bp.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200