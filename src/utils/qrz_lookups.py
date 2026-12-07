import logging
from callsignlookuptools import QrzSyncClient

from utils.callsigns import get_basecall

log = logging.getLogger(__name__)


def lookup_callsign(user: str, password: str, callsign: str):
    '''
    Sends the adif string to the wavelog instance.

    :param str user: qrz.com username
    :param str password: qrz.com password
    :param str callsign: callsign to query
    '''

    qrz = QrzSyncClient(user, password)

    try:
        callsign = get_basecall(callsign)
        result = qrz.search(callsign)

        s = result.address.state if result.address.state is not None else ''

        return {
            'callsign': result.callsign,
            'name': result.name.formatted_name,
            'addr': f'{result.address.city}, {s} {result.address.country}',
            'image': result.image.url
        }
    except Exception as e:
        log.error("Error occurred while looking up callsign", exc_info=e)
        raise
