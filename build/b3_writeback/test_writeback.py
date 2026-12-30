import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import pytest
from fake_sap import FlakyStaging
import writeback as wb

REC = {"triage_ref": "TR5001", "source_id": "CMP7001", "category": "Near miss", "urgency": "P2"}

def test_key_is_stable():
    assert wb.make_key("TR5001") == wb.make_key("TR5001", 1) != wb.make_key("TR5001", 2)

def test_happy_path_no_sleep():
    s, slept = FlakyStaging(), []
    assert wb.write_with_retry(s, REC, sleep=slept.append) == "OK"
    assert slept == [] and len(s.rows) == 1

def test_retries_with_exponential_backoff():
    s, slept = FlakyStaging(fail_before=3), []
    assert wb.write_with_retry(s, REC, sleep=slept.append) == "OK"
    assert slept == [0.5, 1, 2] and len(s.rows) == 1

def test_gives_up_without_sleeping_after_last_attempt():
    s, slept = FlakyStaging(fail_before=99), []
    with pytest.raises(wb.WriteFailed):
        wb.write_with_retry(s, REC, max_attempts=3, sleep=slept.append)
    assert slept == [0.5, 1] and s.calls == 3

def test_lost_ack_does_not_create_a_duplicate():
    s = FlakyStaging(lose_ack_on=[1])
    assert wb.write_with_retry(s, REC, sleep=lambda x: None) == "DUPLICATE_IGNORED"
    assert len(s.rows) == 1

def test_bad_data_is_not_retried():
    s = FlakyStaging()
    with pytest.raises(ValueError):
        wb.write_with_retry(s, {"category": "x"}, sleep=lambda x: None)
    assert s.calls == 0

A = [{"triage_ref": f"TR{i}", "source_id": f"C{i}", "category": "Near miss", "urgency": "P2"} for i in range(1, 7)]
A[0]["urgency"] = "P1"
def wo(n, src, cat="Near miss", urg="P2", by="service-account", st="Open"):
    return {"work_order_id": f"WO-{n}", "source_id": src, "category": cat, "urgency": urg, "created_by": by, "status": st}

def test_reconcile_finds_each_problem():
    W = [wo(1, "C1", urg="P3"),            # TR1 downgraded P1 -> P3
         wo(2, "C2", cat="Housekeeping"),  # TR2 changed
         wo(3, "C3"), wo(4, "C3"),         # TR3 duplicate
         wo(5, "C5", st="Cancelled"),      # TR5 cancelled; TR4 and TR6 missing
         wo(6, "X9", by="supervisor-a")]   # unexpected
    r = wb.reconcile(A, W)
    assert r == {"missing": ["TR4", "TR6"], "duplicates": ["TR3"], "changed": ["TR2"],
                 "downgraded": ["TR1"], "cancelled": ["TR5"], "unexpected": ["WO-6"]}

def test_reconcile_clean_day():
    W = [wo(i, f"C{i}", urg="P1" if i == 1 else "P2") for i in range(1, 7)]
    assert all(v == [] for v in wb.reconcile(A, W).values())

def test_reconcile_real_files_run():
    import csv
    d = os.path.join(os.path.dirname(__file__), "..", "..", "data")
    rd = lambda n: list(csv.DictReader(open(os.path.join(d, n), newline="", encoding="utf-8")))
    r = wb.reconcile(rd("triage_approved_day.csv"), rd("work_orders_day.csv"))
    assert set(r) == {"missing", "duplicates", "changed", "downgraded", "cancelled", "unexpected"}
