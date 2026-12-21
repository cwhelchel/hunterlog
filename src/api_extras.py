
import base64
import configparser
import io
import json
import os
import platform
import subprocess
import time
import qrcode
import webview
from db.db import DataBase
from db.models.parks import ParkSchema
from fs import glob
from fs.data_file import DataFile
from programs.program import Program
import logging as L

from fs.glob import hl_data_dir, migrate_to_platformdirs, log_file
from utils.adif import AdifLog
from utils.pywebview_util import call_js, call_js_raw


log = L.getLogger(__name__)


def _response(success: bool, message: str, **kwargs) -> str:
    '''
    Returns a dumped json string from the given inputs.

    :param bool success: indicates if response is pass or fail
    :param str message: default message to return
    :param any kwargs: any keyword arguments are included in the json
    '''
    return json.dumps({
        'success': success,
        'message': message,
        **kwargs
    })


class ExtrasApi:
    def __init__(self, db: DataBase, programs: dict[str, Program]):
        self.db = db
        self.programs = programs
        self._migration_flag = False

    def open_folder_select_dialog(self):
        filename = webview.windows[0] \
            .create_file_dialog(
            webview.FOLDER_DIALOG)
        if not filename:
            return _response(False, 'No directory selected')

        return _response(True, '', path=filename[0])

    def migrate_to_new_hunterlog(self, path):
        log.debug(f"migrating {path} data to platformdirs...")

        if (path is not None or path != ''):
            msg = "Migration will now proceed! Hunterlog will immediately close if it is successful. Otherwise the migration failed."  # NOQA E501
            call_js_raw(f'alert("{msg}");')
            files_migrated = migrate_to_platformdirs(path)

        if files_migrated:
            webview.windows[0].destroy()
            # this is probably not needed since we destroy the window
            return _response(True, "Migration successful")

        return _response(False, "Migration failed")

    def open_user_data_dir(self):
        log.debug('opening user data directory via subprocess module')

        try:
            path = hl_data_dir.parent

            if platform.system() == "Windows":
                os.startfile(path)
            elif platform.system() == "Darwin":  # macOS
                subprocess.Popen(["open", path])
            else:  # Linux
                subprocess.Popen(["xdg-open", path])
        except Exception as ex:
            log.error(
                'error opening file explorer for user data dir', exc_info=ex)
            return _response(False, 'Error opening file explorer')

        return _response(True, '')

    def open_user_log_file(self):
        log.debug('opening log file')

        try:
            path = log_file

            if platform.system() == "Windows":
                os.startfile(path)
            elif platform.system() == "Darwin":  # macOS
                subprocess.Popen(["open", path])
            else:  # Linux
                subprocess.Popen(["xdg-open", path])
        except Exception as ex:
            log.error(
                'error opening log file', exc_info=ex)
            return _response(False, 'Error opening log file')

        return _response(True, '')

    def check_migration_flag(self):
        return _response(True, '', migrate_flag=self._migration_flag)

    def export_park_data(self) -> str:
        '''
        Dumps the entire parks table into a file named 'park_export.json'.

        This can then be later used to import. This is useful to avoid having
        to download park info from the POTA endpoints.
        '''
        log.debug("export_park_data: dumping parks table...")
        parks = self.db.parks.get_parks()
        schema = ParkSchema()
        data = schema.dumps(parks, many=True)

        timestamp = time.strftime("%Y%m%d-%H%M%S")
        fn = f"park_export_{timestamp}.json"

        ft = ('JSON files (*.json)',)

        filename = webview.windows[0] \
            .create_file_dialog(
                webview.SAVE_DIALOG,
                save_filename=fn,
                file_types=ft)

        if not filename:
            # user cancelled
            return _response(True, "")

        path = filename
        log.info(f'exporting park table to {path}')

        with open(path, "w") as out:
            out.write(data)

        return _response(True, "Park data exported successfully")

    def import_park_data(self) -> str:
        '''
        Loads previously exported park data from a file into the parks table.

        The opposite of :meth:`export_park_data`
        '''
        log.debug("import_park_data: loading table...")

        ft = ('JSON files (*.json)',)

        filename = webview.windows[0] \
            .create_file_dialog(
                webview.OPEN_DIALOG,
            file_types=ft)

        if not filename:
            # user cancelled
            return _response(True, "")

        with open(filename[0], "r") as input:
            text = input.read()
            obj = json.loads(text)
            self.db.parks.import_park_data(obj)

        log.debug("import_park_data: import finished")
        return _response(True, "Park data imported successfully", persist=True)

    def export_qsos(self):
        '''
        Exports the QSOs logged with this logger app into a file.
        '''
        try:
            qs = self.db.qsos.get_qsos_from_app()
            my_call = self.db.config.get_value('my_call')
            my_grid6 = self.db.config.get_value('my_grid6')

            timestamp = time.strftime("%Y%m%d-%H%M%S")
            fn = f"{timestamp}_hl_export.adi"

            ft = ('ADIF files (*.adi;*.adif)',)

            filename = webview.windows[0] \
                .create_file_dialog(
                    webview.SAVE_DIALOG,
                    save_filename=fn,
                    file_types=ft)

            if not filename:
                # user cancelled
                return _response(True, "")

            my_log = AdifLog(filename=filename)
            for q in qs:
                if (q.freq == ''):
                    log.warning('exporting: no freq in qso, skipping')
                    continue

                my_log.log_qso(q, my_call, my_grid6)

            return _response(True, "QSOs exported successfully")
        except Exception as ex:
            log.exception("Error exporting QSOs to ADIF file")
            return _response(
                False, "Error exporting QSOs from DB", ext=str(ex))

    def set_logging_level(self, log_level: str):
        log.debug(f'setting root logger log_level to {log_level}')

        # setting root should affect all getLogger(__name__) loggers
        obj = L.getLogger("root")
        obj.setLevel(level=log_level)

        # persist the changes to the logging.conf file
        try:
            df = glob.log_conf_file
            log.info(f'log df path: {df}')
            config = configparser.ConfigParser()
            config.read(df)
            config['logger_root']['level'] = log_level
            with open(df, 'w', encoding='utf-8') as out:
                config.write(out)
        except Exception as ex:
            log.error('error writing logging.conf', exc_info=ex)
            return _response(False, 'Update of logging.conf file failed.')

        return _response(True, '')

    def get_logging_level(self):
        log.debug('getting log level')

        # setting root should affect all getLogger(__name__) loggers
        obj = L.getLogger("root")
        level = obj.getEffectiveLevel()

        log.debug(f'current log level {level}')
        return _response(True, '', log_level=level)

    def set_pairing_code(self, mobile_pairing_code: str):
        log.debug(f'setting mobile server pair code {mobile_pairing_code}')
        self.pair_code = mobile_pairing_code
        return _response(True, '')

    def set_mobile_server_ip(self, address, port):
        log.debug(f'setting mobile url {address} {port}')
        if address is None:
            return _response(False, 'Address is null')
        addr = f"https://{address}:{port}"
        self.mobile_server_addr = addr
        return _response(True, '')

    def get_pairing_code(self):
        log.debug('getting mobile server pair code')
        code = self.pair_code
        return _response(True, '', pairing_code=code)

    def get_pairing_qr_code(self):
        log.debug('getting mobile server QR code')
        code = self.pair_code
        addr = f"{self.mobile_server_addr}/pair?code={code}"

        # version=None and fit=True generates smallest version that fits data
        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_L,
            box_size=10,
            border=4,
        )
        qr.add_data(addr)
        qr.make(fit=True)
        qr_img = qr.make_image()
        buffer = io.BytesIO()
        qr_img.save(buffer, format="PNG")
        qr_img_base64 = base64.b64encode(buffer.getvalue()).decode("utf-8")
        return _response(True, '', qr_code=qr_img_base64, url=addr)

    def get_paired_devices(self):
        paired_devs = None
        try:
            file = DataFile("paired_devices.json").full_path
            with open(file, "r") as f:
                paired_devs = json.load(f)
            if not isinstance(paired_devs, dict):
                return _response(False, 'Tokens file not a valid json dict')
        except Exception as e:
            log.error('get_paired_devices error', exc_info=e)
            return _response(False, 'error reading saved tokens')

        return _response(True, '', devices=paired_devs)

    def delete_paired_device(self, token: str):
        paired_devs = None
        try:
            df = DataFile("paired_devices.json")

            with open(df.full_path, "r") as f:
                paired_devs = json.load(f)
            if not isinstance(paired_devs, dict):
                return _response(False, 'Tokens file not a valid json dict')

            result = paired_devs.pop(token, None)

            if result is None:
                return _response(False, 'Token not found')

            content = json.dumps(paired_devs, indent=2)
            df.write(content)
        except Exception as e:
            log.error('delete_paired_device error', exc_info=e)
            return _response(False, 'error deleting token')

        return _response(True, '')

    def get_connected_clients(self):
        log.debug('getting connected clients')
        count = getattr(self, 'connected_client_count', 0)
        return _response(True, '', client_count=count)

    def set_connected_clients(self, count: int):
        log.debug(f'setting connected clients: {count}')
        self.connected_client_count = count

        # trigger front end to call get_connected_clients to update connected
        # client count display
        call_js("updateConnections")

        return _response(True, '')

    def _initialize_migration_flag(self):
        # check for migration flag
        migration_df = DataFile(".migrate")
        user_callsign = self.db.config.get_value('my_call')

        log.debug(f"checking migration file {migration_df} and call {user_callsign}")  # NOQA E501

        if (migration_df.exists):
            if user_callsign == "N0CALL":
                # set flag to show migration popup in front end.
                log.info("setting migration flag in API")
                self._migration_flag = True

            # delete the .migrate file so this never runs again.
            if not migration_df.delete():
                log.error('could not delete migration flag file')
            else:
                log.info('migration flag file deleted')
