"""A check day other than the first harvest is flagged by the row's own `until_is_harvest_day` column."""
from playable.build import FIRST_HARVEST, harvest_day


def test_first_harvest_day_is_flagged():
    assert harvest_day({"from": "", "until": FIRST_HARVEST}) == {"fh": False, "uh": True}


def test_explicit_flag_column():
    assert harvest_day({"from": "2016-07-08", "until": "2026-12-08", "until_is_harvest_day": "true"}) == \
        {"fh": False, "uh": True}
    assert harvest_day({"from": "2016-07-08", "until": "2022-05-20", "until_is_harvest_day": ""}) == \
        {"fh": False, "uh": False}
