import datetime
from typing import Optional
import re
import logging as L

from db.models.spot_comments import SpotComment

log = L.getLogger(__name__)


cache: dict[str, tuple] = {}

# pattern for old PoLo style spot comments - this may become outdated as
# pota has added otherReferences to spots and I expect PoLo will support it

polo_pat = r"\b([0-9n]+-fer:)?((?:\s*[a-zA-Z0-9]{2}-[0-9]{4,5}|TEST){1,})"


def get_multi_data(
        activator: str,
        all_cmts: list[SpotComment],
        other_refs: str
) -> tuple[Optional[str], Optional[str]]:
    """Extract multi-operator and additional park references.

    Args:
        activator: Spotter identifier whose comments should be inspected.
        all_cmts: Spot comments to search for multi-operation data.
        other_refs: new pota api supplied csv list of other references

    Returns:
        A tuple containing the other operators and the additional park
        references, respectively. Each value is ``None`` when no match is
        found.
    """

    if all_cmts is None:
        return None, None

    cache_time = datetime.datetime.now(datetime.timezone.utc)
    now = cache_time
    key = f'{activator}-{len(all_cmts)}'

    # log.debug(f'comments {all_cmts}.')
    # log.debug(f'key {key}')

    cached = cache.get(key)
    if cached:
        log.debug(f'cache hit {cached}')
        c_ops, c_parks, t = cached
        if (now - t) < datetime.timedelta(minutes=1):
            return c_ops, c_parks

    mop_cmts = [cmt for cmt in all_cmts if cmt.comments and "{With:" in cmt.comments]  # NOQA E501
    act_cmts = [cmt for cmt in all_cmts if cmt.spotter == activator and cmt is not None]  # NOQA E501

    # log.debug(f'multiop cmts {mop_cmts}')
    # log.debug(f'activator cmts {act_cmts}')

    others = None
    for cmt in mop_cmts:
        # log.debug(f'testing1 {cmt.comments}')
        match = re.findall(r"{With:([^}]*)}", cmt.comments)
        if match:
            # log.debug(f'got match {match}')
            others = str(match[0]).strip()
            break

    if other_refs is None:
        other_parks = _parse_for_other_parks(act_cmts)
    else:
        other_parks = other_refs

    log.debug(f'multiop result {others}')
    log.debug(f'nfer results {other_parks}')

    cache_time = datetime.datetime.now(datetime.timezone.utc)
    cache[key] = (others, other_parks, cache_time)
    return others, other_parks


def _parse_for_other_parks(act_cmts) -> Optional[str]:
    other_parks = None
    for cmt in act_cmts:
        if (cmt.comments is None):
            continue
        # log.debug(f'testing2 {cmt.comments}')

        match = re.findall(r"{Also:([^}]*)}", cmt.comments)
        if match:
            # log.debug(f'potaplus got match {match}')
            other_parks = str(match[0]).strip()
            break

        match = re.findall(polo_pat, cmt.comments)
        if match:
            # log.debug(f'polo got match {match}')
            nfer_text, other_parks = match[0]
            other_parks = str(other_parks).strip().replace(' ', ',')
            break
    return other_parks
