"""B3 - Reliable write-back to the SAP staging table, and a nightly reconciliation.

Run the tests:  pytest build/b3_writeback -q
"""
import time
from collections import defaultdict

URGENCY_RANK = {"P1": 1, "P2": 2, "P3": 3}


class WriteFailed(Exception):
    """Raised when all attempts failed."""


def make_key(triage_ref, version=1):
    """Return an idempotency key. The same inputs must always give the same key,
    e.g. 'TR5001:v1'. (A random key would create duplicates on retry.)"""
    return f"{triage_ref}:v{version}"


def write_with_retry(staging, record, max_attempts=4, base_delay=0.5, sleep=time.sleep):
    """Write record (a dict with 'triage_ref' and optional 'version') to staging.write(key, record).

    - Use make_key so a retry can never create a second row.
    - On TimeoutError wait base_delay * 2**(attempt-1) seconds (0.5, 1, 2 ...) using `sleep`, then retry.
      Do not sleep after the last attempt.
    - After max_attempts failures raise WriteFailed.
    - A record without 'triage_ref' is bad data: raise ValueError at once and do NOT retry.
    - Return the staging result string on success.
    """
    if not isinstance(record, dict) or not record.get("triage_ref"):
        raise ValueError("record missing required 'triage_ref'")
    key = make_key(record["triage_ref"], record.get("version", 1))
    last_exc = None
    for attempt in range(1, max_attempts + 1):
        try:
            return staging.write(key, record)
        except TimeoutError as exc:
            last_exc = exc
            if attempt < max_attempts:
                sleep(base_delay * (2 ** (attempt - 1)))
    raise WriteFailed(f"Failed after {max_attempts} attempts: {last_exc}") from last_exc


def reconcile(approved, work_orders):
    """Compare yesterday's approved triage rows with the work orders SAP created.

    approved:    dicts with triage_ref, source_id, category, urgency
    work_orders: dicts with work_order_id, source_id, category, urgency, created_by, status
    Match on source_id. Return a dict of SORTED lists:
      missing     - triage_refs with no work order
      duplicates  - triage_refs with 2+ work orders
      changed     - triage_refs whose work order has a different category
      downgraded  - triage_refs whose work order urgency is LOWER priority than approved (P1 -> P2 ...)
      cancelled   - triage_refs whose work order status is 'Cancelled'
      unexpected  - work_order_ids whose source_id is not in approved
    """
    by_source = defaultdict(list)
    for wo in work_orders:
        by_source[wo["source_id"]].append(wo)

    approved_sources = {a["source_id"] for a in approved}

    missing = []
    duplicates = []
    changed = []
    downgraded = []
    cancelled = []

    for a in approved:
        ref = a["triage_ref"]
        src = a["source_id"]
        wos = by_source.get(src, [])
        if not wos:
            missing.append(ref)
            continue
        if len(wos) >= 2:
            duplicates.append(ref)
        if any(w.get("category") != a.get("category") for w in wos):
            changed.append(ref)
        a_rank = URGENCY_RANK.get(a.get("urgency"), 999)
        if any(URGENCY_RANK.get(w.get("urgency"), 999) > a_rank for w in wos):
            downgraded.append(ref)
        if any(w.get("status") == "Cancelled" for w in wos):
            cancelled.append(ref)

    unexpected = [
        wo["work_order_id"]
        for wo in work_orders
        if wo["source_id"] not in approved_sources
    ]

    return {
        "missing": sorted(set(missing)),
        "duplicates": sorted(set(duplicates)),
        "changed": sorted(set(changed)),
        "downgraded": sorted(set(downgraded)),
        "cancelled": sorted(set(cancelled)),
        "unexpected": sorted(set(unexpected)),
    }


if __name__ == "__main__":
    import csv, json
    rd = lambda p: list(csv.DictReader(open(p, newline="", encoding="utf-8")))
    print(json.dumps(reconcile(rd("data/triage_approved_day.csv"), rd("data/work_orders_day.csv")), indent=2))