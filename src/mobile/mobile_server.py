from datetime import datetime, timezone
import json
import logging
import secrets
import sys
import threading
from pathlib import Path

from flask import Flask, jsonify, session, render_template, request, url_for
from werkzeug.serving import make_server
from flask_socketio import SocketIO, emit

from mobile.certs import hl_create_certs
from mobile.filters import spot_age, spot_icon
from mobile.utils import add_token, get_mobile_ip, is_authenticated, load_tokens, save_tokens, token_to_six_digit_code, update_token  # NOQA
from mobile.wrappers import requires_auth, validate_body


log = logging.getLogger(__name__)
MOBILE_PORT = 7300
MAX_REQUEST_SIZE = 64 * 1024


# Flag or state variable to trigger reload
needs_refresh = False

socketio = SocketIO()


thread = None
thread_lock = threading.Lock()

connected_clients = set()


def background_loop(api):
    count = 0
    while True:
        # Always use socketio.sleep(), NOT time.sleep()
        socketio.sleep(1)
        count += 1
        freq = ""
        num = 0
        swr_f = 0
        s_meter = 0
        resp = json.loads(api.cat.get_freq())
        if resp.get("success"):
            freq = resp.get("fx")

        resp = json.loads(api.cat.get_ptt())
        if resp.get("success"):
            is_ptt = resp.get("ptt")
            num = int(is_ptt)

        resp = json.loads(api.cat.get_s_meter())
        if resp.get("success"):
            dbm = resp.get("meter")
            s_meter = float(dbm)

        resp = json.loads(api.cat.get_swr())
        if resp.get("success"):
            swr = resp.get("swr")
            swr_f = float(swr)

        # Use socketio.emit() instead of the standalone emit() function
        socketio.emit(
            'update_data',
            {
                'count': count,
                'freq': freq,
                'ptt': num,
                's_meter_dbm': s_meter,
                'swr': swr_f
            }
        )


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


def create_mobile_app(api, pairing_code, on_qso_logged=None):
    app = Flask(
        __name__,
        template_folder=str(_web_asset_path("templates")),
        static_folder=str(_web_asset_path("static")),
    )
    app.config["MAX_CONTENT_LENGTH"] = MAX_REQUEST_SIZE
    app.config["PAIRING_CODE"] = pairing_code

    app.jinja_env.filters['spot_age'] = spot_age
    app.jinja_env.filters['spot_icon'] = spot_icon

    socketio.init_app(app)

    @app.before_request
    def log_mobile_request():
        if request.path.startswith("/api/"):
            log.info("mobile client %s: %s %s",
                     request.remote_addr, request.method, request.path)

    @app.after_request
    def disable_caching(response):
        response.headers["Cache-Control"] = "no-store"
        return response

    @app.errorhandler(413)
    def request_too_large(_error):
        return jsonify(message="Request is too large"), 413

    @app.get("/")
    def mobile_home():
        return render_template("mobile.html", spots={})

    @app.get("/api/spots")
    @requires_auth
    def get_spots():
        try:
            sort_mode = session.get("sort_mode") or "activator"
            spots = json.loads(api.get_spots())
            if (sort_mode == "frequency"):
                spots.sort(key=lambda x: float(x[sort_mode]))
            else:
                spots.sort(key=lambda x: x[sort_mode])
            log.debug(f'sorted spots {spots}')
            return render_template("partials/spot_row.html", spots=spots, now=datetime.now(timezone.utc))  # NOQA
        except Exception:
            log.exception("Mobile spot request failed")
            return jsonify(message="Request failed; check the desktop log"), 500  # NOQA E501

    @app.post("/api/spot/query")
    @requires_auth
    @validate_body(required_fields=["activator", "reference"])
    def query_for_spot(body):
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
    @requires_auth
    def get_qso_from_spot(spot_id):
        if not spot_id.isdecimal() or int(spot_id) <= 0:
            return jsonify(message="Invalid spot id"), 400

        try:
            result = json.loads(api.get_qso_from_spot(int(spot_id)))
            if not result.get("success"):
                return jsonify(message=result.get("message", "Spot not found")), 404  # NOQA E501
            return jsonify(qso=result["qso"])
        except Exception:
            log.exception("Mobile QSO preparation failed")
            return jsonify(message="Request failed; check desktop log"), 500

    @app.post("/api/qsy")
    @requires_auth
    @validate_body(required_fields=["freq", "mode"])
    def qsy_to(data):
        freq = data["freq"]
        mode = data["mode"]

        try:
            result = json.loads(api.cat.qsy_to(freq, mode))
            if not result.get("success"):
                msg = result.get("message", "Error QSYing")
                if msg == "CAT offline.":
                    return jsonify(message=msg), 404
                return jsonify(message=msg), 500

            return jsonify(success=True)
        except Exception as ex:
            log.exception("Mobile QSY error", exc_info=ex)
            return jsonify(message="Request failed; check desktop log"), 500

    @app.post('/api/sort')
    @requires_auth
    @validate_body(required_fields=["sort_mode"])
    def set_sort_mode(data):
        new_mode = data["sort_mode"]
        session["sort_mode"] = new_mode
        return jsonify(success=True)

    @app.post("/api/log")
    @requires_auth
    @validate_body(required_fields=["spot_id", "qso"])
    def log_qso(body):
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
    @requires_auth
    @validate_body(required_fields=["filter_type", "filter_value"])
    def set_filter(body):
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
        log.debug('pair endpoint')

        ACTIVE_PAIRING_CODE = app.config["PAIRING_CODE"]
        code = request.args.get('code', default=None)

        log.debug(f'active code {ACTIVE_PAIRING_CODE}')
        log.debug(f'received code {code}')

        if not ACTIVE_PAIRING_CODE or code != ACTIVE_PAIRING_CODE:
            return jsonify({"error": "Invalid or expired pairing code"}), 400

        # Invalidate the one-time code
        ACTIVE_PAIRING_CODE = None

        # Generate permanent token for this phone
        permanent_token = secrets.token_urlsafe(32)
        add_token(
            permanent_token,
            request.headers.get("User-Agent"),
            request.remote_addr
        )

        return jsonify({
            "status": "paired",
            "api_token": permanent_token,
            'redirect_url': url_for('mobile_home')
        })

    @socketio.on("connect")
    def handle_connect(auth):
        # refuse the socketio connection if no token is given
        if not auth or 'token' not in auth or auth.get('token') == "":
            raise ConnectionRefusedError('Missing authentication token')

        if not is_authenticated(auth['token']):
            raise ConnectionRefusedError('Token not authenticated')

        # were auth'd here. update token metadata
        update_token(auth["token"], request.remote_addr)

        # filters set on the desktop will limit what's shown on the mobile ui
        # we need to clear it when a user connects and they can filter down
        # on mobile side
        api.set_all_filters_to_default()

        connected_clients.add(request.sid)
        c = len(connected_clients)
        log.debug(f"Connected: {request.sid} Total: {c}")

        # just a basic setter shouldn't throw or return anything meaningful
        api.extras.set_connected_clients(c)

        global thread
        with thread_lock:
            if thread is None:
                thread = socketio.start_background_task(
                    background_loop,
                    api)

    @socketio.on("disconnect")
    def handle_disconnect():
        connected_clients.discard(request.sid)
        c = len(connected_clients)
        log.debug(f"Disconnected: {request.sid} Total: {c}")
        api.extras.set_connected_clients(c)

    @socketio.on("handshake")
    def handle_handshake(data):
        log.debug(f'handshake from client: {str(data)}')

        # todo: maybe we add some startup data to send back and forth. but for
        # now its nothing
        emit("handshake_resp", {"msg": "i dont shake hands"})

    return app


class MobileServer:
    def __init__(self, api, on_qso_logged=None, port=MOBILE_PORT):
        secret = secrets.token_urlsafe(24)

        self.pair_code = token_to_six_digit_code(secret)
        self.lan_ip = get_mobile_ip()
        certs = hl_create_certs(self.lan_ip)

        app = create_mobile_app(api, self.pair_code, on_qso_logged)
        app.secret_key = secret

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
            self.thread.join(timeout=20)
        self.server.server_close()

    def refresh_spots(self):
        global needs_refresh
        log.debug('setting needs_refresh to True to trigger SSE')
        needs_refresh = True
        socketio.emit("refresh_event", {"data": "none"})
