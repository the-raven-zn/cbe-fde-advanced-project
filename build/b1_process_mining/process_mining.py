"""B1 - Process mining on the work-order event log (standard library only).

Event log columns: case_id, activity, timestamp, resource, site.
Each function below has a docstring that says what it must return.
Run the tests:  pytest build/b1_process_mining -q
"""
import csv
from collections import Counter, defaultdict
from datetime import datetime
from statistics import median

FMT = "%Y-%m-%d %H:%M"


def load_events(path):
    """Return a list of dicts with keys case_id, activity, timestamp (datetime), site."""
    rows = []
    with open(path, newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append({
                "case_id": r["case_id"],
                "activity": r["activity"],
                "timestamp": datetime.strptime(r["timestamp"], FMT),
                "site": r["site"],
            })
    return rows


def traces(events):
    """Return {case_id: [activity, ...]} with each case's activities in time order."""
    grouped = defaultdict(list)
    for ev in events:
        grouped[ev["case_id"]].append((ev["timestamp"], ev["activity"]))
    return {
        cid: [act for _, act in sorted(items, key=lambda x: x[0])]
        for cid, items in grouped.items()
    }


def variants(events):
    """Return a Counter: tuple of activities -> number of cases that followed it."""
    t = traces(events)
    return Counter(tuple(acts) for acts in t.values())


def transition_hours(events, site=None):
    """Return {(from_activity, to_activity): [hours, ...]} for each pair of consecutive
    steps inside a case. If site is given, use only cases of that site."""
    grouped = defaultdict(list)
    case_sites = {}
    for ev in events:
        cid = ev["case_id"]
        grouped[cid].append((ev["timestamp"], ev["activity"]))
        if cid not in case_sites and ev.get("site"):
            case_sites[cid] = ev["site"]

    out = defaultdict(list)
    for cid, items in grouped.items():
        if site is not None and case_sites.get(cid) != site:
            continue
        ordered = sorted(items, key=lambda x: x[0])
        for (t1, a1), (t2, a2) in zip(ordered, ordered[1:]):
            out[(a1, a2)].append((t2 - t1).total_seconds() / 3600.0)
    return dict(out)


def median_hours(events, site=None):
    """Return {(from, to): median hours} using transition_hours."""
    th = transition_hours(events, site=site)
    return {k: median(v) for k, v in th.items() if v}


def slowest_transition(events, site=None):
    """Return ((from, to), median_hours) for the transition with the largest median."""
    meds = median_hours(events, site=site)
    return max(meds.items(), key=lambda x: x[1])


def site_medians(events, transition):
    """Return {site: median hours} for one transition, e.g. ("Planned", "Scheduled")."""
    sites = sorted({ev["site"] for ev in events if ev.get("site")})
    out = {}
    for s in sites:
        meds = median_hours(events, site=s)
        if transition in meds:
            out[s] = meds[transition]
    return out


if __name__ == "__main__":
    ev = load_events("data/work_order_events.csv")
    print("cases:", len(traces(ev)))
    print("top variants:")
    for v, n in variants(ev).most_common(3):
        print(f"  {n:4d}  {' > '.join(v)}")
    print("slowest transition:", slowest_transition(ev))