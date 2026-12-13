
import threading
import logging as L
from typing import Callable
from programs.apis import SotaApi, PotaApi, WwffApi, WwbotaApi
from programs.apis.whota import WhotaApi

logging = L.getLogger(__name__)


class DownloadThread(threading.Thread):
    def __init__(self, event: threading.Event,
                 progs: any,
                 post_callback: Callable[[dict[str, any]], None]):
        '''
        Creates a new instance of DownloadThread

        :param threading.Event event: the stopper event.
        :param any progs: the configured list of enabled programs. stored in db
        :param Callable post_callback: a function thats called after download
            of spots. Signature: callback_func(x : dict[str,any]) -> None
        '''
        threading.Thread.__init__(self, daemon=True)
        self.lock = threading.Lock()
        self.stopped = event
        self.post_callback = post_callback

        self.config = {}

        # progs is like dict like: {"POTA": true, "SOTA": false, ... }
        for sig, enabled in progs.items():
            is_enabled = enabled
            self.config[sig] = is_enabled

        # all apis must have method get_spots()
        self.apis = {
            "POTA": PotaApi(),
            "SOTA": SotaApi(),
            "WWFF": WwffApi(),
            "WWBOTA": WwbotaApi(),
            "WHOTA": WhotaApi()
        }

        self.spots = {}

        # init spot objects for all sigs even if not used
        for sig in progs.keys():
            self.spots[sig] = None

    def run(self):
        logging.debug("download thread run")
        while True:
            with self.lock:
                self.download()

            if self.post_callback:
                self.post_callback(self.spots)

            if self.stopped.wait(45.0):
                break

    def download(self):
        for sig, api in self.apis.items():
            try:
                if self.config[sig]:
                    self.spots[sig] = api.get_spots()
            except Exception as e:
                logging.error(
                    "error in getting spots for: " + sig,
                    exc_info=e)
                self.spots[sig] = None

    def get_spots(self) -> dict[any]:
        with self.lock:
            return self.spots
