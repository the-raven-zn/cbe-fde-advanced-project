import os, sys
from datetime import datetime, timedelta
sys.path.insert(0, os.path.dirname(__file__))
import process_mining as pm

T0 = datetime(2027, 3, 1, 8, 0)
def ev(case, act, hours, site="S01"):
    return {"case_id": case, "activity": act, "timestamp": T0 + timedelta(hours=hours), "site": site}

LOG = [  # deliberately out of time order
    ev("A", "Planned", 5), ev("A", "Created", 0), ev("A", "Done", 15),
    ev("B", "Created", 0), ev("B", "Planned", 7), ev("B", "Done", 17, "S02"),
    ev("C", "Created", 0, "S02"), ev("C", "Done", 3, "S02"),
]

def test_traces_are_time_ordered():
    assert pm.traces(LOG)["A"] == ["Created", "Planned", "Done"]

def test_variants_count_cases():
    v = pm.variants(LOG)
    assert v[("Created", "Planned", "Done")] == 2
    assert v[("Created", "Done")] == 1

def test_transition_hours():
    h = pm.transition_hours(LOG)
    assert sorted(h[("Created", "Planned")]) == [5, 7]
    assert h[("Planned", "Done")] == [10, 10]

def test_site_filter_uses_case_site():
    h = pm.transition_hours(LOG, site="S02")
    assert list(h) == [("Created", "Done")]

def test_median_and_slowest():
    m = pm.median_hours(LOG)
    assert m[("Created", "Planned")] == 6
    assert pm.slowest_transition(LOG) == (("Planned", "Done"), 10)

def test_site_medians():
    assert pm.site_medians(LOG, ("Created", "Planned")) == {"S01": 6}
    assert pm.site_medians(LOG, ("Created", "Done")) == {"S02": 3}

def test_real_file_loads():
    path = os.path.join(os.path.dirname(__file__), "..", "..", "data", "work_order_events.csv")
    events = pm.load_events(path)
    assert len(events) > 1000 and isinstance(events[0]["timestamp"], datetime)
    assert len(pm.traces(events)) == 240
