
"""
Jinja template filters for use in the Jinja html templates.

Load these in at app creation
"""

from datetime import datetime, timezone
import logging as L

log = L.getLogger(__name__)


def spot_age(spotTime: str):
    now = datetime.now(timezone.utc)
    t: datetime = datetime.fromisoformat(spotTime)
    spot_time = t.replace(tzinfo=timezone.utc)
    diff = now - spot_time
    age_minutes = int(diff.seconds // 60)

    class_name = ""
    if age_minutes < 5:
        class_name = "green-age"
    elif age_minutes < 10:
        class_name = "normal-age"
    elif age_minutes < 15:
        class_name = "normal-age"
    elif age_minutes < 15:
        class_name = "yellow-age"
    elif age_minutes < 20:
        class_name = "orange-age"
    else:
        class_name = "red-age"

    return f"<em class='{class_name}'>{age_minutes} min</em>"


def spot_icon(spot_source: str):
    res = ""
    if spot_source == 'POTA':
        res = '<i class="fa-solid fa-tree pota"></i>'
    elif spot_source == 'SOTA':
        res = '<i class="fa-solid fa-mountain sota"></i>'
    elif spot_source == 'WWFF':
        res = '<i class="fa-solid fa-leaf wwff"></i>'
    elif spot_source == 'WWBOTA':
        res = '<i class="fa-solid fa-explosion wwbota"></i>'
    elif spot_source == 'WHOTA':
        res = '<i class="fa-solid fa-stroopwafel whota"></i>'

    return res
