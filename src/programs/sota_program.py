from collections import defaultdict
import csv
from io import StringIO
import re
from db.models.parks import Park
from db.models.qsos import Qso
from programs.apis.iapi import IApi
from programs.program import Program
from db.db import DataBase
from db.models.spots import Spot
import sqlalchemy as sa
import logging as L
import time

from programs.apis import SotaApi
from utils.metadata import Metadata

log = L.getLogger(__name__)


class SotaProgram(Program):

    def __init__(self, db: DataBase):
        super().__init__(db)
        # seen_regions is read for every program, enabled or not.
        # update_spots only runs for enabled ones, so without this a
        # disabled program crashes the background update thread.
        self.regions = list[str]()

    @property
    def seen_regions(self) -> list[str]:
        return self.regions

    @property
    def api(self) -> IApi:
        self.sota_api = SotaApi() if self.sota_api is None else self.sota_api
        return self.sota_api

    def test_reference_str(self, ref: str) -> bool:
        if re.match(r"[a-zA-Z0-9]{2,3}\/[a-zA-Z0-9]{2}-[0-9]{3}", ref):
            return True
        return False

    def get_reference(self,
                      ref: str,
                      pull_from_api: bool = True) -> Park:
        if ref is None:
            log.error("get_reference: summit ref was None")
            return

        log.debug(f"get_reference: getting summit {ref}")
        summit = self.db.parks.get_park(ref)

        if summit is None and pull_from_api:
            log.info(f"summit not found in db {ref}")
            api_res = SotaApi().get_summit(ref)
            log.debug(f"summit data from api {api_res}")
            to_add = self.parse_ref_data(api_res)
            if to_add:
                self.db.session.add(to_add)
                self.db.session.commit()
            summit = self.db.parks.get_park(ref)
        elif summit.name is None:
            log.info(f"{ref} summit found but half-loaded. pulling from api")
            self._update_ref_in_db(summit)
            summit = self.db.parks.get_park(ref)

        return summit

    def update_spots(self, spots, metadata: Metadata):
        self.regions = list[str]()
        start_time = time.perf_counter()

        if spots is None:
            log.warning('sota spots object is Null')
            return

        for sota in spots:
            # the sota spots are returned in a descending spot time order.
            # where the first spot is the newest.
            sota_to_add = Spot()
            sota_to_add.init_from_sota(sota)

            sota_to_add.continent = SotaProgram.continents.find_continent_sota(
                sota_to_add.reference.split('/')[0]
            )

            sota_to_add.county = self.get_county(sota_to_add.reference)

            # this is sota association code
            self.regions.append(sota_to_add.locationDesc)

            statement = sa.select(Spot) \
                .filter_by(activator=sota['activatorCallsign']) \
                .filter_by(spot_source='SOTA') \
                .order_by(Spot.spotTime.desc())
            row = self.db.session.execute(statement).first()

            # if query returns something, dont add the old spot
            if row:
                if row[0].spotTime < sota_to_add.spotTime:
                    # this check is probably not needed, this'll prob die
                    log.debug("removing and replacing old sota spot")
                    self.db.session.expunge(row[0])
                    self.db.session.add(sota_to_add)
                else:
                    # treat old spots as comments
                    act = sota_to_add.activator
                    ref = sota_to_add.reference
                    cmts = [
                        {
                            'spotId': sota_to_add.spotId,
                            'spotTime': sota_to_add.spotTime.isoformat(),
                            'spotter': sota['callsign'],
                            'comments': sota['comments'],
                            'frequency': str(sota_to_add.frequency),
                            'source': 'RBN' if sota['callsign'] == 'RBNHOLE' else 'SOTA',  # noqa
                            'mode': sota_to_add.mode
                        }
                    ]

                    # log.debug(f"adding wwff spot cmts {cmts}")

                    self.db.insert_spot_comments(act, ref, cmts)
            else:
                self.db.session.add(sota_to_add)

            meta = metadata.get_metadata(sota_to_add.spotId)
            if meta:
                sota_to_add.park_hunts = meta.park_hunts
                sota_to_add.op_hunts = meta.op_hunt
                sota_to_add.hunted = meta.hunted_flag
                sota_to_add.hunted_bands = meta.hunted_bands
                sota_to_add.is_hidden = meta.is_hidden
            else:
                log.warning(f"cache miss {sota_to_add.spotId}")

            # self.update_spot_metadata(sota_to_add)

        end_time = time.perf_counter()
        elapsed_time = end_time - start_time
        log.debug(f"SOTA Elapsed time: {elapsed_time:.6f} seconds")

    def build_qso(self, spot: Spot) -> Qso:
        name = spot.name
        if spot.grid4 == '':
            sota_api = SotaApi()
            summit = sota_api.get_summit(spot.reference)
            if (summit is None):
                m = f"summit data not found for {spot.reference}. " \
                    + "setting lat/lon of spot to (0,0)"
                log.warning(m)
                spot.grid4 = 'JJ00'
                spot.grid6 = 'JJ00aa'
                spot.latitude = '0.0'
                spot.longitude = '0.0'
            else:
                spot.grid4 = summit['locator'][:4]
                spot.grid6 = summit['locator']
                spot.latitude = summit['latitude']
                spot.longitude = summit['longitude']
            self.db.session.commit()

        q = Qso()
        q.init_from_spot(spot, name)
        q.sig = 'SOTA'
        self.update_qso_dist_bearing(q)
        return q

    def download_reference_data(self, ref_code: str) -> any:
        return SotaApi().get_summit(ref_code)

    def parse_ref_data(self, summit) -> Park:
        s = Park()
        if summit is None:
            return None
        log.debug(f"parsing summit data: {summit}")
        s.reference = summit['summitCode']
        s.name = summit['name']
        s.grid4 = summit['locator'][:4]
        s.grid6 = summit['locator']
        s.active = 1 if bool(summit['valid']) else 0
        s.latitude = summit['latitude']
        s.longitude = summit['longitude']
        s.parkComments = summit['notes']
        s.accessibility = ''
        s.sensitivity = ''
        s.accessMethods = f"{summit['points']}"
        s.activationMethods = f"{summit['altM']} m - {summit['altFt']} ft"  # noqa E501
        s.agencies = ''
        s.agencyURLs = ''
        s.parkURLs = ''
        s.parktypeId = 0
        s.parktypeDesc = 'SOTA SUMMIT'
        s.locationDesc = summit['regionCode']
        s.locationName = summit['regionName']
        s.entityId = 0
        s.entityName = summit['associationName']
        s.referencePrefix = summit['regionCode']
        s.entityDeleted = 0
        s.firstActivator = ''
        s.firstActivationDate = ''
        s.website = f"https://www.sotadata.org.uk/en/summit/{summit['summitCode']}"  # noqa E501
        return s

    def parse_spots_data(self, spot_data) -> list[Spot]:
        if spot_data is None:
            return []

        res: list[Spot] = []

        for sota in spot_data:
            s = Spot()
            s.init_from_sota(sota)
            res.append(s)
        return res

    def parse_hunt_data(self, data) -> dict[str, int]:
        # data here is a raw string csv from the sota chaser complete log
        # download

        hdr = ['version', 'my_call', 'x', 'date', 'time', 'band',
               'mode', 'call', 'summit', 'comment', 'points']
        csv_file = StringIO(data)
        csv_reader = csv.DictReader(csv_file, delimiter=',', fieldnames=hdr)

        result = defaultdict(int)

        skip_headers = False  # no headers in sota file

        for row in csv_reader:
            if skip_headers:
                skip_headers = False
                continue
            else:
                k = row['summit']
                result[k] += 1

        return result

    def get_county(self, ref) -> str:
        county_str = SotaProgram.county_file.get_county_str(ref, 'SOTA')
        return county_str

    def _update_ref_in_db(self, summit: Park):
        api_res = SotaApi().get_summit(summit.reference)
        log.debug(f"ref data from api {api_res}")

        if api_res:
            temp = self.parse_ref_data(api_res)
            summit.name = temp.name
            summit.grid4 = temp.grid4
            summit.grid6 = temp.grid6
            summit.active = temp.active
            summit.latitude = temp.latitude
            summit.longitude = temp.longitude
            summit.parkComments = temp.parkComments
            summit.accessibility = temp.accessibility
            summit.sensitivity = temp.sensitivity
            summit.accessMethods = temp.accessMethods
            summit.activationMethods = temp.activationMethods
            summit.agencies = temp.agencies
            summit.agencyURLs = temp.agencyURLs
            summit.parkURLs = temp.parkURLs
            summit.parktypeId = temp.parktypeId
            summit.parktypeDesc = temp.parktypeDesc
            summit.locationDesc = temp.locationDesc
            summit.locationName = temp.locationName
            summit.entityId = temp.entityId
            summit.entityName = temp.entityName
            summit.referencePrefix = temp.referencePrefix
            summit.entityDeleted = temp.entityDeleted
            summit.firstActivator = temp.firstActivator
            summit.firstActivationDate = temp.firstActivationDate
            summit.website = temp.website
            self.db.session.commit()
