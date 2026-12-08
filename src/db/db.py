from typing import List
import logging as L
import sqlalchemy as sa
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import scoped_session, sessionmaker


from db.callnotes_query import CallNotesQuery
from db.filters import Filters
from db.models.activators import Activator, ActivatorSchema
from db.models.spot_comments import SpotComment, SpotCommentSchema
from db.models.spots import Spot
from db.park_query import ParkQuery
from db.qso_query import QsoQuery
from db.loc_query import LocationQuery
from db.spot_query import SpotQuery
from db.alerts_query import AlertsQuery
from db.config_query import ConfigQuery
from db.hidden_spots_query import HiddenSpotsQuery
from utils.callsigns import get_basecall
import upgrades

from fs.glob import database_file


Base = declarative_base()

logging = L.getLogger(__name__)
# show sql
# L.getLogger('sqlalchemy.engine').setLevel(L.INFO)


VER_FROM_ALEMBIC = 'ad083738e9d4'
'''
This value indicates the version of the DB scheme the app is made for.

TODO: UPDATE THIS VERSION WHENEVER A ALEMBIC MIGRATION IS CREATED. This is
typically done by running `alembic revision` in the root of the project.
'''


class InitQuery:
    '''Internal DB queries stored here.'''

    def __init__(self, session: scoped_session):
        self.session = session

    # def init_config(self):
    #     current = self.session.query(UserConfig).first()

    #     if current is None:
    #         cs = UserConfigSchema()
    #         logging.debug("creating default user config...")
    #         s = {'my_call': "N0CALL",
    #              'my_grid6': 'FN31pr',
    #              'default_pwr': 1500,
    #              'flr_host': "127.0.0.1",
    #              'flr_port': 12345,
    #              'adif_host': "127.0.0.1",
    #              'adif_port': 12345}
    #         default_config = cs.load(s, session=self.session)
    #         self.session.add(default_config)
    #         self.session.commit()

    def init_alembic_ver(self):

        v = VER_FROM_ALEMBIC

        table_exists = self._check_for_table()

        if not table_exists:
            self.session.execute(sa.text('CREATE TABLE alembic_version(version_num varchar(32) NOT NULL);'))  # noqa E501
            self.session.execute(sa.text(f"INSERT INTO alembic_version(version_num) VALUES ('{v}');"))  # noqa E501
            self.session.commit()
        else:
            # we need to read the vernum
            sql = 'SELECT version_num FROM alembic_version'
            v = self.session.execute(sa.text(sql))
            db_ver = v.fetchone()[0]

            # after this. logging wont work for this execution.
            if (db_ver != VER_FROM_ALEMBIC):
                upgrades.do_upgrade()

    def check_park_refs(self):
        # count num of parks with leading or trailing whitespace
        sql = "select count(reference) from parks where parks.reference like '% ' or parks.reference like ' %' or parks.reference like ' % ';"  # NOQA E501
        res = self.session.execute(sa.text(sql))
        count = res.scalar()
        logging.debug(f"number of trim-able park refs: {count}")
        if count > 0:
            logging.info("trimming parks.reference column")
            t = r"update parks set reference = trim(reference) where " \
                "parks.reference like '% ' " \
                "or parks.reference like ' %' " \
                "or parks.reference like ' % ';"
            self.session.execute(sa.text(t))

    def _check_for_table(self):
        sql = """SELECT name FROM sqlite_master WHERE type='table' AND name='alembic_version';"""  # noqa E501
        r = self.session.execute(sa.text(sql))
        return len(r.all()) > 0


class DataBase:
    def __init__(self):
        db_url = sa.URL.create(drivername="sqlite", database=str(database_file))  # NOQA E501
        engine = sa.create_engine(db_url, poolclass=sa.NullPool)
        self.session = scoped_session(sessionmaker(bind=engine))
        Base.metadata.create_all(engine)

        self._filters = Filters()
        self._iq = InitQuery(self.session)
        self._lq = LocationQuery(self.session)
        self._qq = QsoQuery(self.session)
        self._pq = ParkQuery(self.session)
        self._sq = SpotQuery(self.session, self.filters)
        self._aq = AlertsQuery(self.session)
        self._cnq = CallNotesQuery(self.session)
        self._cq1 = ConfigQuery(self.session)
        self._hsq = HiddenSpotsQuery(self.session)

        # do this FIRST. will upgrade the db to latest schema
        self._iq.init_alembic_ver()
        self._iq.check_park_refs()

        self._sq.delete_all_spots()
        self._hsq.delete_stale_hidden_spots()

        # self._iq.init_config()
        self._cq1.init_config()
        self._cq1.init_config_v2()

        # self._hsq._add_test()

    def commit_session(self):
        '''
        Calls session.commit to save any pending changes to db.

        May be required when for methods that use `delay_commit` param
        '''
        self.session.commit()

    '''
    These properties provide methods that were refactored from this class. If
    a method remains, we can assume its to integrated with other parts to be
    easily refactored.
    '''

    @property
    def config(self) -> ConfigQuery:
        return self._cq1

    @property
    def qsos(self) -> QsoQuery:
        return self._qq

    @property
    def parks(self) -> ParkQuery:
        return self._pq

    @property
    def spots(self) -> SpotQuery:
        return self._sq

    @property
    def locations(self) -> LocationQuery:
        return self._lq

    @property
    def filters(self) -> Filters:
        return self._filters

    @property
    def alerts(self) -> AlertsQuery:
        return self._aq

    @property
    def hidden_spots(self) -> HiddenSpotsQuery:
        return self._hsq

    @property
    def callsign_notes(self) -> CallNotesQuery:
        return self._cnq

    def delete_spots(self):
        '''
        Deletes all spots and spot comments from db
        '''

        logging.info("deleting all spots...")

        self.session.execute(sa.text('DELETE FROM spots;'))
        self.session.execute(sa.text('DELETE FROM comments;'))

        # self._sq.insert_test_spot()  # testing code
        # self._aq.insert_test_alert()  # testing alerts

        self.session.commit()

    def update_activator_stat(self, activator_stat_json) -> int:
        schema = ActivatorSchema()
        x = self.get_activator(activator_stat_json['callsign'])
        if x is None:
            to_add = schema.load(activator_stat_json, session=self.session)
            self.session.add(to_add)
            x = to_add
        else:
            # logging.debug(f"updating activator {x.activator_id}")
            schema.load(activator_stat_json, session=self.session, instance=x)

        self.session.commit()
        return x.activator_id

    def add_activator_from_qrz(self, qrz_data):
        logging.debug('adding activator from qrz data')
        x = self.get_activator(qrz_data['callsign'])
        logging.debug(f'activator should be None. activator: {x}')
        if x is not None:
            # why we here? activator row already exists
            return

        to_add = Activator()
        to_add.is_qrz = True
        to_add.callsign = qrz_data['callsign']
        to_add.qth = qrz_data.get('addr')
        to_add.qrz_img = qrz_data.get('image')
        to_add.name = qrz_data.get('name')
        self.session.add(to_add)
        self.session.commit()

    def get_spot_comments(self, activator, park: str) -> List[SpotComment]:
        return self.session.query(SpotComment) \
            .filter(SpotComment.activator == activator,
                    SpotComment.park == park) \
            .order_by(SpotComment.spotTime.desc()) \
            .all()

    def get_activator(self, callsign: str) -> Activator:
        basecall = get_basecall(callsign)
        return self.session.query(Activator) \
            .filter(Activator.callsign == basecall) \
            .first()

    def get_activator_name(self, callsign: str) -> str:
        act = self.get_activator(callsign)

        if act is None:
            return ""

        return act.name

    def get_activator_by_id(self, id: int) -> Activator:
        return self.session.query(Activator).get(id)

    # def get_user_config(self) -> UserConfig:
    #     return self.session.query(UserConfig).first()

    def get_version(self) -> str:
        sql = 'SELECT version_num FROM alembic_version'
        v = self.session.execute(sa.text(sql))
        return v.fetchone()[0]

    def insert_spot_comments(self,
                             activator: str,
                             park: str,
                             comments: any):

        # TESTING. leave out for now. maybe add back. seems we can leave
        # comments in place and it doesn't matter if it tries to add more...
        # sql = sa.text(f"DELETE FROM comments WHERE activator='{activator}' AND park='{park}' ;")  # noqa E501
        # self.session.execute(sql)
        # self.session.commit()

        if comments is None:
            return

        for x in comments:
            x["activator"] = activator
            x["park"] = park

        # logging.debug(f"inserting {comments}")
        ss = SpotCommentSchema(many=True)
        to_add = ss.load(comments, session=self.session)
        self.session.add_all(to_add)
        self.session.commit()

        # grab more info from spot comments
        self._sq._update_comment_metadata(activator, park)

    # def update_user_config(self, json: any):
    #     schema = UserConfigSchema()
    #     config = self.get_user_config()
    #     schema.load(json, session=self.session, instance=config)
    #     self.session.commit()

    # def build_qso_from_spot(self, spot_id: int) -> Qso:
    #     '''
    #     Builds a new `Qso` with data in the spot table.

    #     Also uses data from Activators table.

    #     :param int spot_id: the spot PK.
    #     :returns an untracked `Qso` object with initialized data.
    #     '''
    #     s = self.spots.get_spot(spot_id)

    #     if (s is None):
    #         q = Qso()
    #         return q

    #     if (s.spot_source == 'POTA'):
    #         a = self.get_activator(s.activator)
    #         name = a.name if a is not None else ""
    #     elif s.spot_source == 'SOTA':
    #         name = s.name
    #         if s.grid4 == '':
    #             sota_api = SotaApi()
    #             summit = sota_api.get_summit(s.reference)
    #             s.grid4 = summit['locator'][:4]
    #             s.grid6 = summit['locator']
    #             s.latitude = summit['latitude']
    #             s.longitude = summit['longitude']
    #             self.session.commit()
    #     elif s.spot_source == 'WWFF':
    #         # TODO
    #         name = s.name
    #         if s.grid4 == '':
    #             wwff_api = WwffApi()
    #             wwff = wwff_api.get_wwff_info(s.reference)
    #             s.grid4 = wwff['locator'][:4]
    #             s.grid6 = wwff['locator']
    #             s.latitude = wwff['latitude']
    #             s.longitude = wwff['longitude']
    #             self.session.commit()

    #     q = Qso()
    #     q.init_from_spot(s, name)
    #     return q

    def check_alerts(self) -> dict[str, list[Spot]]:
        logging.debug("checking alerts...")
        to_alert = self.alerts.check_spots()
        return to_alert

    # def _update_sota_spots(self, sota_spots, regions: list[str]):
    #     start_time = time.perf_counter()

    #     if sota_spots is None:
    #         logging.warning('sota spots object is Null')
    #         return

    #     for sota in sota_spots:
    #         # the sota spots are returned in a descending spot time order.
    #         # where the first spot is the newest.
    #         sota_to_add = Spot()
    #         sota_to_add.init_from_sota(sota)

    #         sota_to_add.continent = self.continents.find_continent_sota(
    #             sota_to_add.reference.split('/')[0]
    #         )

    #         # this is sota association code
    #         regions.append(sota_to_add.locationDesc)

    #         statement = sa.select(Spot) \
    #             .filter_by(activator=sota['activatorCallsign']) \
    #             .filter_by(spot_source='SOTA') \
    #             .order_by(Spot.spotTime.desc())
    #         row = self.session.execute(statement).first()

    #         # if query returns something, dont add the old spot
    #         if row:
    #             if row[0].spotTime < sota_to_add.spotTime:
    #                 # this check is probably not needed, this'll prob die
    #                 logging.debug("removing and replacing old sota spot")
    #                 self.session.expunge(row[0])
    #                 self.session.add(sota_to_add)
    #             else:
    #                 # treat old spots as comments
    #                 act = sota_to_add.activator
    #                 ref = sota_to_add.reference
    #                 cmts = [
    #                     {
    #                         'spotId': sota_to_add.spotId,
    #                         'spotTime': sota_to_add.spotTime.isoformat(),
    #                         'spotter': sota['callsign'],
    #                         'comments': sota['comments'],
    #                         'frequency': str(sota_to_add.frequency),
    #                         'source': 'RBN' if sota['callsign'] == 'RBNHOLE' else 'SOTA',  # noqa
    #                         'mode': sota_to_add.mode
    #                     }
    #                 ]

    #                 # logging.debug(f"adding wwff spot cmts {cmts}")

    #                 self.insert_spot_comments(act, ref, cmts)
    #         else:
    #             self.session.add(sota_to_add)

    #         self.get_spot_metadata(sota_to_add)

    #     end_time = time.perf_counter()
    #     elapsed_time = end_time - start_time
    #     logging.debug(f"SOTA Elapsed time: {elapsed_time:.6f} seconds")

    # def _update_wwff_spots(self, wwff_spots, regions: list[str]):
    #     start_time = time.perf_counter()

    #     if wwff_spots is None:
    #         logging.warning('wwff spots object is Null')
    #         return

    #     id = 0
    #     for wwff in wwff_spots['RCD']:
    #         id = id + 1
    #         # the wwff spots are returned in a descending spot time order.
    #         # where the first spot is the newest.
    #         wwff_to_add = Spot()
    #         wwff_to_add.init_from_wwff(wwff, id)

    #         # this is wwff association code
    #         regions.append(wwff_to_add.locationDesc)

    #         statement = sa.select(Spot) \
    #             .filter_by(activator=wwff_to_add.activator) \
    #             .filter_by(spot_source='WWFF') \
    #             .order_by(Spot.spotTime.desc())
    #         row = self.session.execute(statement).first()

    #         # if query returns something, dont add the old spot
    #         if row:
    #             if row[0].spotTime < wwff_to_add.spotTime:
    #                 # this check is probably not needed, this'll prob die
    #                 logging.debug("removing and replacing old wwff spot")
    #                 self.session.delete(row[0])
    #                 self.session.add(wwff_to_add)
    #             else:
    #                 # treat old spots as comments
    #                 act = wwff_to_add.activator
    #                 ref = wwff_to_add.reference
    #                 cmts = [
    #                     {
    #                         'spotId': id,
    #                         'spotTime': wwff_to_add.spotTime.isoformat(),
    #                         'spotter': wwff['SPOTTER'],
    #                         'comments': wwff['TEXT'],
    #                         'frequency': str(wwff_to_add.frequency),
    #                         'source': wwff_to_add.source,
    #                         'mode': wwff_to_add.mode
    #                     }
    #                 ]
    #                 # logging.debug(f"adding wwff spot cmts {cmts}")
    #                 self.insert_spot_comments(act, ref, cmts)
    #         else:
    #             self.session.add(wwff_to_add)

    #         self.get_spot_metadata(wwff_to_add)

    #     end_time = time.perf_counter()
    #     elapsed_time = end_time - start_time
    #     logging.debug(f"WWFF Elapsed time: {elapsed_time:.6f} seconds")
