import json
from datetime import datetime, timedelta, timezone

from bot import cache


def test_fresh_checkout_without_stamp_counts_as_old(tmp_path):
    f = tmp_path / "x.csv"
    f.write_text("a")                       # frisch ausgecheckt: Datei neu, aber kein Ladedatum
    assert cache.age_days(f) == float("inf")
    cache.mark_fresh(f)
    assert cache.age_days(f) < 0.01


def test_stamp_age(tmp_path):
    f = tmp_path / "x.csv"
    f.write_text("a")
    old = datetime.now(timezone.utc) - timedelta(days=10)
    (tmp_path / "x.csv.stamp").write_text(old.isoformat())
    assert 9.9 < cache.age_days(f) < 10.1
