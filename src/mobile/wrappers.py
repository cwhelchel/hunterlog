
from functools import wraps
import logging as L

from flask import jsonify, request

from mobile.utils import load_tokens

log = L.getLogger(__name__)


def is_authorized() -> tuple[bool, any, int]:
    supplied = request.headers.get("Authorization", "")

    if not supplied.startswith("Bearer "):
        return False, {"error": "Missing token"}, 401

    token = supplied.split(" ", 1)[1]
    tokens = load_tokens()

    if token not in tokens:
        log.warning('given token not found in saved devices')
        return False, {"error": "token not found in saved devices"}, 401

    return True, {}, 200


def requires_auth(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        authed, resp, code = is_authorized()
        if not authed:
            return jsonify(resp), code
        return fn(*args, **kwargs)
    return wrapper


def validate_body(required_fields=None):
    if required_fields is None:
        required_fields = []

    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            # Check Content-Type header
            if not request.is_json:
                return jsonify({
                    "error": "Content-Type must be application/json"
                }), 415

            # safely parse JSON
            data = request.get_json(silent=True)
            if data is None or not isinstance(data, dict):
                return jsonify({"error": "Invalid or empty JSON body"}), 400

            # 3. Check for missing required fields
            missing = [
                field for field in required_fields
                if field not in data or data[field] is None
            ]

            if missing:
                return jsonify({
                    "error": f"Missing required fields: {', '.join(missing)}"
                }), 400

            # Pass the parsed dictionary directly into the route function
            return f(data, *args, **kwargs)
        return wrapper
    return decorator
