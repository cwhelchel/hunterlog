import json
import logging as L

from fs.data_file import DataFile

log = L.getLogger(__name__)


class County:

    pota_list = None
    wwff_list = None
    sota_list = None

    def __init__(self):
        self.file = DataFile('hl_county_file.json')
        if not self.file.exists:
            raise FileNotFoundError(f"County file not found: {self.file.full_path}")  # NOQA

        self.sota_file = DataFile('hl_county_sota_file.json')
        if not self.sota_file.exists:
            raise FileNotFoundError(f"SOTA County file not found: {self.sota_file.full_path}")  # NOQA

        self.init_file()

    def __str__(self):
        return f"<{self.file.name}>"

    def init_file(self):
        lines = self.file.read()
        items = json.loads(lines)

        if County.pota_list is None:
            County.pota_list = {item["POTA-ID"]: {"county": item["COUNTIES"], "state": item["LOCATION"]} for item in items}  # NOQA
            log.debug(f"county file loaded: {len(items)} POTA entries")

        if County.wwff_list is None:
            County.wwff_list = {item["WWFF-ID"]: {"county": item["COUNTIES"], "state": item["LOCATION"]} for item in items}  # NOQA
            log.debug(f"county file loaded: {len(items)} WWFF entries")

        sota_lines = self.sota_file.read()
        sota_items = json.loads(sota_lines)

        if County.sota_list is None:
            County.sota_list = {i["sota_ref"]: {"county": i["county"], "state": i["state"]} for i in sota_items}  # NOQA
            log.debug(f"county file loaded: {len(sota_items)} SOTA entries")

    def find_county(self, ref: str, program: str) -> dict:
        if program == "POTA":
            return County.pota_list.get(ref)
        elif program == "WWFF":
            return County.wwff_list.get(ref)
        elif program == "SOTA":
            return County.sota_list.get(ref)
        else:
            # log.warning(f"unknown reference format: {ref}")
            return None

    def get_county_str(self, ref: str, program: str) -> str:
        county_info = self.find_county(ref, program)
        if county_info:
            state = str(county_info["state"])
            county = str(county_info["county"])

            if state.startswith('US-'):
                state = state[3:]
            return f"{state}, {county}"
        return ""
