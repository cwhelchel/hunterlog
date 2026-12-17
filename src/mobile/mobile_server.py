from datetime import datetime, timezone
import hashlib
import hmac
import json
import logging
import os
import secrets
import socket
import sys
import threading
from pathlib import Path
import time

from flask import Flask, Response, jsonify, render_template, request, url_for
from werkzeug.serving import make_server

from fs.data_file import DataFile
from mobile.certs import hl_create_certs


log = logging.getLogger(__name__)
MOBILE_PORT = 7300
MAX_REQUEST_SIZE = 64 * 1024

TOKENS_FILE = DataFile("paired_devices.json").full_path

# Flag or state variable to trigger reload
needs_refresh = False


def _web_asset_path(folder):
    if getattr(sys, "frozen", False):
        bundle_root = getattr(sys, "_MEIPASS", None)
        if bundle_root is None:
            executable_dir = Path(sys.executable).resolve().parent
            bundle_root = (
                executable_dir.parent / "Resources"
                if sys.platform == "darwin"
                else executable_dir
            )
        bundle_root = Path(bundle_root)
        asset_path = bundle_root / folder
        if asset_path.exists():
            return asset_path
        return bundle_root / "src" / folder
    return Path(__file__).resolve().parent / folder


def load_tokens():
    if not os.path.exists(TOKENS_FILE):
        return {}
    with open(TOKENS_FILE, "r") as f:
        return json.load(f)


def save_tokens(tokens):
    with open(TOKENS_FILE, "w") as f:
        json.dump(tokens, f, indent=2)


def create_mobile_app(api, pairing_code, on_qso_logged=None):
    app = Flask(
        __name__,
        template_folder=str(_web_asset_path("templates")),
        static_folder=str(_web_asset_path("static")),
    )
    app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_SIZE
    app.config["PARING_CODE"] = pairing_code

    @app.after_request
    def disable_caching(response):
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(413)
    def request_too_large(_error):
        return jsonify(message="Request is too large"), 413

    def is_authorized() -> tuple[bool, any, int]:
        log.info('is_authorized')

        supplied = request.headers.get("Authorization", "")
        # return hmac.compare_digest(supplied, "Bearer " + token)

        log.info(f'Authorization hdr: {supplied}')

        if not supplied.startswith("Bearer "):
            return False, {"error": "Missing token"}, 401

        token = supplied.split(" ", 1)[1]
        tokens = load_tokens()

        if token not in tokens:
            log.warning('given token not found in saved devices')
            return False, {"error": "token not found in saved devices"}, 401

        return True, {}, 200

    @app.get("/")
    def mobile_home():
        return render_template("mobile.html", spots={})

    @app.get("/api/spots")
    def get_spots():
        authed, resp, code = is_authorized()
        if not authed:
            return jsonify(resp), code

        try:
            spots = json.loads(api.get_spots())
            spots.sort(key=lambda x: x['activator'])
            return render_template("partials/spot_row.html", spots=spots)
        except Exception:
            log.exception("Mobile spot request failed")
            return jsonify(message="Request failed; check the desktop log"), 500  # NOQA E501

    @app.post("/api/spot/query")
    def query_for_spot():
        authed, resp, code = is_authorized()
        if not authed:
            return jsonify(resp), code

        if not request.is_json:
            return jsonify(message="Expected a JSON request"), 400

        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return jsonify(message="Invalid request body"), 400

        activator = body.get("activator")
        reference = body.get("reference")
        if (
            not isinstance(activator, str)
            and not isinstance(reference, str)
        ):
            return jsonify(message="Invalid activation data"), 400

        try:
            # api returns spot json if found or _response object
            result = json.loads(api.query_for_spot(activator, reference))

            if "success" in result.keys():
                return jsonify(message="Error in query"), 500

            # we only want to return spotId and callsign to keep traffic small
            return jsonify(
                spot_id=result.get('spotId'),
                activator=result.get('activator')
            )
        except Exception:
            log.exception("query for spot failed")
            return jsonify(message="Request failed; check desktop log"), 500

    @app.get("/api/spot/<spot_id>/qso")
    def get_qso_from_spot(spot_id):
        authed, resp, code = is_authorized()
        if not authed:
            return jsonify(resp), code

        if not spot_id.isdecimal() or int(spot_id) <= 0:
            return jsonify(message="Invalid spot id"), 400

        try:
            result = json.loads(api.get_qso_from_spot(int(spot_id)))
            if not result.get("success"):
                return jsonify(message=result.get("message", "Spot not found")), 404  # NOQA E501
            return jsonify(qso=result["qso"])
        except Exception:
            log.exception("Mobile QSO preparation failed")
            return jsonify(message="Request failed; check the desktop log"), 500  # NOQA E501

    @app.post("/api/log")
    def log_qso():
        authed, resp, code = is_authorized()
        if not authed:
            return jsonify(resp), code

        if not request.is_json:
            return jsonify(message="Expected a JSON request"), 400

        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return jsonify(message="Invalid request body"), 400

        spot_id = body.get("spot_id")
        qso = body.get("qso")
        if (
            not isinstance(spot_id, int)
            or isinstance(spot_id, bool)
            or spot_id <= 0
            or not isinstance(qso, dict)
        ):
            return jsonify(message="Invalid QSO data"), 400

        required_fields = ("call", "freq", "mode", "sig", "sig_info")
        if any(
            not isinstance(qso.get(field), str) or not qso[field].strip()
            for field in required_fields
        ):
            return jsonify(
                message="Callsign, frequency, mode, and reference are required"
            ), 400

        try:
            result = json.loads(api.log_qso(qso, spot_id))
            if not result.get("success"):
                return jsonify(
                    message=result.get("message", "Unable to log QSO")
                ), 400
        except Exception:
            log.exception("Mobile QSO logging failed")
            return jsonify(
                message="QSO logging failed; check the desktop log before retrying"  # NOQA E501
            ), 500

        try:
            refreshed = json.loads(
                api.refresh_spot(spot_id, qso["call"], qso["sig_info"])
            )
            if not refreshed.get("success"):
                result["message"] = (
                    "QSO logged; spot status could not be refreshed"
                )
        except Exception:
            log.exception("Mobile QSO logged but spot refresh failed")
            result["message"] = "QSO logged; spot status could not be refreshed"  # NOQA E501

        if on_qso_logged is not None:
            try:
                on_qso_logged()
            except Exception:
                log.exception(
                    "Mobile QSO logged but desktop view refresh failed")
                result["message"] = (
                    "QSO logged; desktop view could not be refreshed"
                )

        return jsonify(result)

    @app.post('/api/filter')
    def set_filter():
        authed, resp, code = is_authorized()
        if not authed:
            return jsonify(resp), code

        if not request.is_json:
            return jsonify(message="Expected a JSON request"), 400

        body = request.get_json(silent=True)
        if not isinstance(body, dict):
            return jsonify(message="Invalid request body"), 400

        try:
            filter_type = body.get("filter_type")
            filter_val = body.get("filter_value")

            if filter_val == "":
                if filter_type == 'mode':
                    api.set_mode_filter([])
                if filter_type == 'band':
                    api.set_band_filter([])
                if filter_type == 'continent':
                    api.set_continent_filter([])
            else:
                if filter_type == 'mode':
                    api.set_mode_filter([filter_val])
                if filter_type == 'band':
                    f = [int(filter_val)]
                    api.set_band_filter(f)
                if filter_type == 'continent':
                    api.set_continent_filter([filter_val])
        except Exception as ex:
            # none of the JsApi set_xxx_filter return anything. they just write
            # the db's internal filers.
            log.error("error setting filter", exc_info=ex)
            return jsonify(
                message="Error setting filter"
            ), 500

        return jsonify(message="Filters set"), 200

    @app.route("/pair", methods=["GET"])
    def pair_page():
        code = request.args.get('code', default=None)
        return render_template("pair.html", pair_code=code)

    @app.route("/pair", methods=["POST"])
    def pair_device():
        """Mobile app calls this once with the pairing code."""
        # global ACTIVE_PAIRING_CODE
        log.debug('pair endpoint')

        ACTIVE_PAIRING_CODE = app.config["PARING_CODE"]
        code = request.args.get('code', default=None)

        log.debug(f'active code {ACTIVE_PAIRING_CODE}')
        log.debug(f'received code {code}')

        if not ACTIVE_PAIRING_CODE or code != ACTIVE_PAIRING_CODE:
            return jsonify({"error": "Invalid or expired pairing code"}), 400

        # Invalidate the one-time code
        ACTIVE_PAIRING_CODE = None

        # Generate permanent token for this phone
        permanent_token = secrets.token_urlsafe(32)
        tokens = load_tokens()
        tokens[permanent_token] = {
            "paired_at": datetime.now(tz=timezone.utc).isoformat(),
            "user_agent": request.headers.get("User-Agent", "Unknown Device")
        }
        save_tokens(tokens)

        return jsonify({
            "status": "paired",
            "api_token": permanent_token,
            'redirect_url': url_for('mobile_home')
        })

    @app.route('/trigger-refresh')
    def trigger():
        global needs_refresh
        needs_refresh = True
        return "Refresh triggered"

    @app.route('/stream')
    def stream():
        log.debug('starting event_stream for SSE')

        def event_stream():
            global needs_refresh
            while True:
                if needs_refresh:
                    needs_refresh = False
                    yield "data: reload\n\n"
                time.sleep(0.5)

        return Response(event_stream(), mimetype="text/event-stream")

    @app.before_request
    def log_mobile_request():
        if request.path.startswith("/api/"):
            log.info("mobile client %s: %s %s",
                     request.remote_addr, request.method, request.path)

    return app


def get_mobile_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(("192.0.2.1", 9))
            address = probe.getsockname()[0]
            return address if not address.startswith("127.") else None
        except OSError:
            return None


def token_to_six_digit_code(token: str, salt: bytes = b"") -> str:
    digest = hmac.new(salt, token.encode("utf-8"), hashlib.sha256).digest()
    offset = digest[-1] & 0x0F
    code_int = (
        ((digest[offset] & 0x7F) << 24)
        | ((digest[offset + 1] & 0xFF) << 16)
        | ((digest[offset + 2] & 0xFF) << 8)
        | (digest[offset + 3] & 0xFF)
    ) % 1_000_000
    return f"{code_int:06d}"


class MobileServer:
    def __init__(self, api, on_qso_logged=None, port=MOBILE_PORT):
        self.pair_code = token_to_six_digit_code(secrets.token_urlsafe(24))
        app = create_mobile_app(api, self.pair_code, on_qso_logged)
        self.lan_ip = get_mobile_ip()
        certs = hl_create_certs(self.lan_ip)
        self.server = make_server(
            "0.0.0.0",
            port,
            app,
            threaded=True,
            # ssl_context="adhoc"
            ssl_context=certs
        )
        self.thread = threading.Thread(
            target=self.server.serve_forever,
            name="hunterlog-mobile-server",
            daemon=True,
        )

    @property
    def server_lan_ip(self):
        return self.lan_ip

    @property
    def port(self):
        return self.server.server_port

    @property
    def pairing_code(self):
        return self.pair_code

    def start(self):
        log.info(f'starting mobile server on {self.port}')
        self.thread.start()

    def stop(self):
        if self.thread.is_alive():
            log.info('shutting down mobile server')
            self.server.shutdown()
            self.thread.join(timeout=2)
        self.server.server_close()

    def refresh_spots(self):
        global needs_refresh
        log.debug('setting needs_refresh to True to trigger SSE')
        needs_refresh = True
