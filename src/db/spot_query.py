from datetime import datetime, timedelta, timezone
import time
import sqlalchemy as sa
from sqlalchemy.orm import scoped_session
from sqlalchemy import select
import re
import logging as L

from db.filters import Filters
from db.models.spot_comments import SpotComment
from db.models.spots import Spot

logging = L.getLogger(__name__)


class SpotQuery:
    def __init__(self,
                 session: scoped_session,
                 filters: Filters):
        '''
        Ctor for SpotQuery
        :param scoped_session session: the db session object
        :param filters: the Filters object. provides db filtering terms for
                        returning the list of spots
        '''
        self.session = session
        self._flts = filters

    def delete_all_spots(self):
        self.session.execute(sa.text('DELETE FROM spots;'))
        self.session.execute(sa.text('DELETE FROM comments;'))
        self.session.commit()

    def get_spots(self):
        '''
        Get all the spots after applying the current filters: band, region, and
        QRT filters
        '''
        and_flts = []
        or_flts = []
        and_flts = self._flts.get_and_filters()
        mode_flts = self._flts._get_mode_filters()
        band_flts = self._flts._get_band_filters()
        or_flts = self._flts.get_or_filters()

        # logging.debug(f"get_spots filter {and_flts} {or_flts}")

        x = self.session.query(Spot) \
            .filter(sa.and_(*and_flts)) \
            .filter(sa.or_(*mode_flts)) \
            .filter(sa.or_(*or_flts))

        bfs = []
        for bf in band_flts:
            bfs.append(sa.and_(*bf))
        x = x.filter(sa.or_(*bfs))
        return x.all()

    def get_all_live_spots(self):
        # get all the spots that are NOT qrt
        x = self.session.query(Spot) \
            .filter(Spot.is_qrt == False)  # noqa E712

        return x.all()

    def get_spot(self, id: int) -> Spot:
        return self.session.query(Spot).get(id)

    def get_spot_by_actx(self, activator: str, park: str) -> Spot:
        return self.session.query(Spot) \
            .filter(
                sa.and_(Spot.activator == activator,
                        Spot.reference == park)) \
            .first()

    def get_wsjtx_spots(self) -> list[Spot]:
        worst = ['FT8', 'FT4']
        sql = select(Spot).where(Spot.mode.in_(worst))
        return self.session.execute(sql).scalars().all()

    def get_wsjtx_spot(self, callsign: str) -> Spot:
        worst = ['FT8', 'FT4']
        sql = select(Spot) \
            .where(Spot.mode.in_(worst)) \
            .where(Spot.activator == callsign)
        return self.session.execute(sql).scalars().first()

    def get_stale_spots(self, max_age_minutes: int) -> list[Spot]:
        now = datetime.now(timezone.utc)
        dt = now - timedelta(minutes=max_age_minutes)

        res = self.session.query(Spot) \
            .filter(Spot.spotTime < dt) \
            .all()

        return res

    def delete_stale_spots(self, max_age_minutes: int):
        '''
        Remove or expunge old spots.

        :param int max_age_minutes: positive int
        '''
        stale = self.get_stale_spots(max_age_minutes)

        logging.debug(f'expunging #{len(stale)} stale spots')

        for spot in stale:
            # logging.debug(f'stale: {spot}')
            self.session.expunge(spot)
            self.session.delete(spot)

    def insert_test_spot(self):
        # test data
        test = Spot()
        test.spotId = int(time.time())
        test.spot_source = 'POTA'
        test.activator = "NU4J"
        test.reference = "K-TEST"
        test.grid4 = "FL31"
        test.grid6 = "FL31vt"
        test.spotTime = datetime.now(timezone.utc)
        test.spotter = "HUNTER-LOG"
        test.mode = "CW"
        test.locationDesc = "TC-TC"
        test.latitude = "21.8022"
        test.longitude = "-72.17"
        test.name = "TEST"
        test.parkName = "TEST"
        test.comments = "A TEST SPOT FROM HL"
        test.frequency = "7200"
        test.hunted_bands = ""
        test.is_qrt = False
        test.hunted = False
        test.otherReferences = "US-9798,US-1234"
        self.session.add(test)
        self.session.commit()

        test_cmt = SpotComment()
        test_cmt.activator = 'NU4J'
        test_cmt.spotId = test.spotId
        test_cmt.spotter = 'NU4J'
        test_cmt.frequency = '7200'
        test_cmt.mode = 'CW'
        test_cmt.park = 'K-TEST'
        test_cmt.comments = '{this is a test} {With: N0CALL,W1AW}'
        # test_cmt.comments = "{this is a test} {With: N0CALL,W1AW} {Also: US-9798,US-1234}"  # NOQA
        # test_cmt.comments = "some text US-9798 US-1234"  # general style
        # test_cmt.comments = "2-fer: US-9798 US-1234"  # POLO style
        test_cmt.source = "test"
        test_cmt.band = "40m"
        test_cmt.spotTime = datetime.now(timezone.utc)
        self.session.add(test_cmt)
        self.session.commit()

    def _update_comment_metadata(self, activator: str, park: str):
        # logging.debug(f"_update_comment_metadata: {activator} at {park}")
        wpm = r'^RBN \d+ dB (\d+) WPM.*'
        spot = self.get_spot_by_actx(activator, park)
        if spot is None:
            return

        act_comments = []
        comments = self.session.query(SpotComment) \
            .filter(
                sa.and_(SpotComment.activator == activator,
                        SpotComment.park == park))\
            .order_by(SpotComment.spotTime.desc()) \
            .all()

        for c in comments:
            if c.source == "RBN" and c.mode == "CW":
                m = re.match(wpm, c.comments)
                if m and spot.cw_wpm is None:
                    spot.cw_wpm = m.group(1)
            if c.spotter == activator:
                # logging.debug(f"appending activator cmt {c.comments}")
                if c.comments is not None:
                    act_comments.append(c.comments)

        spot.act_cmts = "|".join(act_comments)
        self.session.commit()
