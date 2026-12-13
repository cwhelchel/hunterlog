from datetime import datetime
import re
from db.db import DataBase
from db.models.parks import Park
from db.models.qsos import Qso
from programs.apis.iapi import IApi
from programs.program import Program
from db.models.spots import Spot
import sqlalchemy as sa
import logging as L
import time

from programs.apis import WhotaApi
from utils.distance import Distance
from utils.metadata import Metadata

log = L.getLogger(__name__)

ID_BASE_OFFSET = 2000
WAFFLE_PAT = r"WHOTA-([a-zA-Z0-9]{2})-([0-9]{4})"


class WhotaProgram(Program):

    def __init__(self, db: DataBase):
        super().__init__(db)
        self.regions = list[str]()
        self.waho_api = WhotaApi()

    @property
    def seen_regions(self) -> list[str]:
        return self.regions

    @property
    def api(self) -> IApi:
        return self.waho_api

    def download_reference_data(self, ref_code: str) -> any:
        return self.api.get_reference(ref_code)

    def parse_ref_data(self, api_data) -> Park:
        s = Park()
        if api_data is None:
            return None

        try:
            lat = api_data['lat']
            lon = api_data['lon']
            grid = Distance.latlon_to_maidenhead(lat, lon)
        except Exception as e:
            log.warning(f'error converting LatLon to grid {lat} {lon}',
                        exc_info=e)
            grid = ''

        active = 1 if api_data['active'] is True else 0

        s.reference = api_data['ref']
        s.name = api_data['name']
        s.grid4 = grid[:4]
        s.grid6 = grid
        s.active = active
        s.latitude = api_data['lat']
        s.longitude = api_data['lon']
        s.parkComments = ''
        s.accessibility = ''
        s.sensitivity = ''
        s.accessMethods = ''
        s.activationMethods = ''
        s.agencies = ''
        s.agencyURLs = ''
        s.parkURLs = ''
        s.parktypeId = 0
        s.parktypeDesc = 'WHOTA REF'
        s.locationDesc = s.reference[:8]  # set this for alert filters
        s.locationName = ''
        s.entityId = 291  # DXCC id for USA
        s.entityName = ''
        s.referencePrefix = ''
        s.entityDeleted = 0
        s.firstActivator = ''
        s.firstActivationDate = ''
        s.website = f'https://whota.app/locations/{s.reference}'
        return s

    def parse_spots_data(self, spots) -> list[Spot]:
        if spots is None:
            return None

        spots: list[Spot] = []

        for spot_data in spots:
            to_add = Spot()
            try:
                to_add = self._json_to_spot(spot_data)
                spots.append(to_add)
            except Exception as ex:
                log.warning(f'bad wwbota spot {spot_data}', exc_info=ex)
                continue

        return spots

    def test_reference_str(self, ref: str) -> bool:
        if re.match(WAFFLE_PAT, ref):
            return True
        return False

    def get_reference(
            self,
            ref: str,
            pull_from_api: bool = True) -> Park:
        if ref is None:
            log.error("get_reference: WAHO ref was None")
            return

        log.debug(f"get_reference: getting WAHO {ref}")
        waho = self.db.parks.get_park(ref)

        log.debug(f'got waho {waho}')

        if waho is None and pull_from_api:
            log.info(f"WAHO not found in db {ref}. pulling from api...")

            api_res = self.api.get_reference(ref)
            log.debug(f"WAHO data from api {api_res}")

            to_add = self.parse_ref_data(api_res)

            if to_add:
                self.db.session.add(to_add)
                self.db.session.commit()
            waho = self.db.parks.get_park(ref)
        elif waho.name is None:
            # who knows if we'll have half loaded park rows this with WHOTA.
            # the program is very new and I dont know of any exported stats.
            log.info(f"{ref} waho found but half-loaded. pulling from api")
            self._update_ref_in_db(waho)
            waho = self.db.parks.get_park(ref)

        return waho

    def update_spots(self, spots, metadata: Metadata):
        self.regions = list[str]()
        start_time = time.perf_counter()

        if spots is None:
            log.warning('WHOTA spots object is Null')
            return

        for json in spots:
            # the sota spots are returned in a descending spot time order.
            # where the first spot is the newest.
            to_add = self._json_to_spot(json)

            # i think its a safe bet that it's just one continent
            to_add.continent = "NA"

            # override here to provide county of waho.
            # get on that will ya, Marty
            to_add.county = self.get_county(to_add.reference)

            # this is sota association code
            self.regions.append(to_add.locationDesc)

            statement = sa.select(Spot) \
                .filter_by(activator=json['activator']) \
                .filter_by(spot_source='WHOTA') \
                .order_by(Spot.spotTime.desc())
            row = self.db.session.execute(statement).first()

            # if query returns something, dont add the old spot
            if row:
                if row[0].spotTime < to_add.spotTime:
                    # this check is probably not needed, this'll prob die
                    log.debug("removing and replacing old waho spot")
                    self.db.session.expunge(row[0])
                    self.db.session.add(to_add)
                else:
                    # treat old spots as comments
                    act = to_add.activator
                    ref = to_add.reference
                    cmts = [
                        {
                            'spotId': to_add.spotId,
                            'spotTime': to_add.spotTime.isoformat(),
                            'spotter': json['callsign'],
                            'comments': json['comments'],
                            'frequency': str(to_add.frequency),
                            'source': 'WHOTA',
                            'mode': to_add.mode
                        }
                    ]
                    self.db.insert_spot_comments(act, ref, cmts)
            else:
                self.db.session.add(to_add)

            meta = metadata.get_metadata(to_add.spotId)
            if meta:
                to_add.park_hunts = meta.park_hunts
                to_add.op_hunts = meta.op_hunt
                to_add.hunted = meta.hunted_flag
                to_add.hunted_bands = meta.hunted_bands
                to_add.is_hidden = meta.is_hidden
            else:
                log.warning(f"cache miss {to_add.spotId}")

            self.update_spot_metadata(to_add)

        end_time = time.perf_counter()
        elapsed_time = end_time - start_time
        log.debug(f"WHOTA Elapsed time: {elapsed_time:.6f} seconds")

    def build_qso(self, spot: Spot) -> Qso:
        if (spot is None):
            return Qso()

        a = self.db.get_activator(spot.activator)
        name = a.name if a is not None else ""

        q = Qso()
        q.init_from_spot(spot, name)
        q.sig = 'WHOTA'
        self.update_qso_dist_bearing(q)
        return q

    def parse_hunt_data(self, data) -> dict[str, int]:
        # no old hunt data to parse afaik
        return {}

    def _json_to_spot(self, json) -> Spot:
        s = Spot()
        id = int(json['id'])

        s.spotId = ID_BASE_OFFSET + id
        s.activator = str(json['activator']).upper()
        s.mode = str(json['mode']).upper()

        try:
            f_khz = str(json['freq_khz'])
            s.frequency = 0.0 if f_khz == '' else f_khz
        except Exception as ex:
            log.warning('error reading freq', exc_info=ex)
            s.frequency = 0.0

        s.reference = json["ref"]
        s.name = json['name']

        try:
            t = json['time'].replace('Z', '')
            temp = datetime.fromisoformat(t)
        except ValueError:
            raise
        s.spotTime = temp

        s.spotter = json['spotter']
        s.comments = json['comment']
        s.source = json['source']  # 'manual' or 'rbn'

        s.locationDesc = s.reference[:8]

        s.cw_wpm = json.get('wpm')  # may or maynot be there
        # s.???? = json.get('snr')  # todo: find a place for this

        s.latitude = float(json['lat'])
        s.longitude = float(json['lon'])

        grid = Distance.latlon_to_maidenhead(s.latitude, s.longitude)
        s.grid4 = grid[:4]
        s.grid6 = grid

        s.count = 0
        s.expire = 0
        s.spot_source = 'WHOTA'
        s.hunted_bands = ""
        s.is_qrt = False  # no qrt support in spot?
        s.act_cmts = ''
        s.invalid = False

        return s

    def _update_ref_in_db(self, park_row: Park):
        api_res = self.api.get_reference(park_row.reference)
        log.debug(f"ref data from api {api_res}")

        if api_res:
            temp = self.parse_ref_data(api_res)
            park_row.name = temp.name
            park_row.grid4 = temp.grid4
            park_row.grid6 = temp.grid6
            park_row.active = temp.active
            park_row.latitude = temp.latitude
            park_row.longitude = temp.longitude
            park_row.parkComments = temp.parkComments
            park_row.accessibility = temp.accessibility
            park_row.sensitivity = temp.sensitivity
            park_row.accessMethods = temp.accessMethods
            park_row.activationMethods = temp.activationMethods
            park_row.agencies = temp.agencies
            park_row.agencyURLs = temp.agencyURLs
            park_row.parkURLs = temp.parkURLs
            park_row.parktypeId = temp.parktypeId
            park_row.parktypeDesc = temp.parktypeDesc
            park_row.locationDesc = temp.locationDesc
            park_row.locationName = temp.locationName
            park_row.entityId = temp.entityId
            park_row.entityName = temp.entityName
            park_row.referencePrefix = temp.referencePrefix
            park_row.entityDeleted = temp.entityDeleted
            park_row.firstActivator = temp.firstActivator
            park_row.firstActivationDate = temp.firstActivationDate
            park_row.website = temp.website
            self.db.session.commit()
