import datetime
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


VER_FROM_ALEMBIC = '1ee1106ba8ba'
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

        # clear out spots to hold new ones
        self.session.execute(sa.text('DELETE FROM spots;'))

        # remove this. add it to startup stuff somewhere else
        # self.session.execute(sa.text('DELETE FROM comments;'))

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

    def get_most_recent_spot_comment(self, activator: str, park: str):
        return self.session.query(SpotComment) \
            .filter(SpotComment.activator == activator,
                    SpotComment.park == park) \
            .order_by(SpotComment.inserted.desc()) \
            .first()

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

        now = datetime.datetime.now(datetime.timezone.utc)

        for x in comments:
            x["activator"] = activator
            x["park"] = park
            x["inserted"] = now.isoformat()

        # add_all somehow doesn't end up duplicating a bunch of spot comments

        # logging.debug(f"inserting {comments}")
        ss = SpotCommentSchema(many=True)
        to_add = ss.load(comments, session=self.session)
        self.session.add_all(to_add)
        self.session.commit()

        # grab more info from spot comments
        self._sq._update_comment_metadata(activator, park)

    def check_alerts(self) -> dict[str, list[Spot]]:
        logging.debug("checking alerts...")
        to_alert = self.alerts.check_spots()
        return to_alert
