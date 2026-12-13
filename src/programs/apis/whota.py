import requests
import logging as L
from cachetools.func import ttl_cache
from programs.apis.iapi import IApi
from utils.http_session import http

logging = L.getLogger(__name__)

# Waffle Houses on the air
# see https://whota.app/docs#/

# spots endpoint returns last hour of spots. newest first
SPOT_URL = "https://whota.app/api/spots"
LOCATIONS_URL = "https://whota.app/api/locations/"


class WhotaApi(IApi):
    '''Class that calls the GMA WWFF endpoints and returns their results'''

    def get_spots(self):
        '''Return current spots from WHOTA API'''
        response = http.get(SPOT_URL)
        logging.debug(response)
        if response.status_code == 200:
            try:
                j = response.json()
            except requests.JSONDecodeError as ex:
                logging.warning("bad json in get_spots", exc_info=ex)
                return None
            return j

    @ttl_cache(ttl=24*60*60)  # 24 hours of cache
    def get_reference(self, waho_ref: str):
        '''Returns the API json data for the given reference '''
        response = http.get(LOCATIONS_URL + waho_ref)
        if response.status_code == 200:
            j = response.json()
            return j
