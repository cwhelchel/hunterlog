import logging
from callsignlookuptools import QrzSyncClient
from callsignlookuptools.common.exceptions import CallsignLookupError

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
        i = result.image.url if result.image is not None else None

        return {
            'callsign': result.callsign,
            'name': result.name.formatted_name,
            'addr': f'{result.address.city}, {s} {result.address.country}',
            'image': i
        }
    except CallsignLookupError as le:
        log.info(f'callsign not found on qrz.com {callsign}', exc_info=le)
        return None
    except Exception as e:
        log.error("Error occurred while looking up callsign", exc_info=e)
        return None
