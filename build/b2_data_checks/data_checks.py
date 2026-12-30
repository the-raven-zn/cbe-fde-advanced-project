"""B2 - Data-quality checker for the work-order sample (standard library only).

Rows are dicts read from data/data_quality_sample.csv with keys:
wo_id, site, equipment_tag, vendor_id, sap_vendor_name, procurement_vendor_name, notes_text, photo_file.
Run the tests:  pytest build/b2_data_checks -q
"""
import csv
import re
from collections import defaultdict

TAG_PATTERN = re.compile(r"\b[PCVMEF]-\d{4}[AB]?\b")   # e.g. P-1204A, V-220 is NOT a tag (3 digits)
NOISE_WORDS = {"co", "company", "llc", "est", "ltd"}


def load_rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def missing_tag_rate(rows):
    """Share of rows whose equipment_tag is empty (0 to 1)."""
    if not rows:
        return 0.0
    missing = sum(1 for r in rows if not (r.get("equipment_tag") or "").strip())
    return missing / len(rows)


def tag_from_note(note):
    """Return the first equipment tag found in a free-text note, or None."""
    if not note:
        return None
    m = TAG_PATTERN.search(note)
    return m.group(0) if m else None


def recoverable_tags(rows):
    """Return [(wo_id, tag), ...] for rows with an EMPTY equipment_tag whose note contains a tag."""
    found = []
    for r in rows:
        if not (r.get("equipment_tag") or "").strip():
            tag = tag_from_note(r.get("notes_text") or "")
            if tag:
                found.append((r["wo_id"], tag))
    return found


def duplicate_vendor_ids(rows):
    """Return {sap_vendor_name: {vendor_id, ...}} only for names that appear with 2+ different vendor_ids."""
    by_name = defaultdict(set)
    for r in rows:
        name = (r.get("sap_vendor_name") or "").strip()
        vid = (r.get("vendor_id") or "").strip()
        if name and vid:
            by_name[name].add(vid)
    return {k: v for k, v in by_name.items() if len(v) >= 2}


def normalise_name(name):
    """Lower-case, remove punctuation, drop NOISE_WORDS, remove spaces. 'AL FARIS TRADING CO.' -> 'alfaristrading'."""
    s = (name or "").lower()
    s = re.sub(r"[^\w\s]", " ", s)
    tokens = [t for t in s.split() if t and t not in NOISE_WORDS]
    return "".join(tokens)


def name_mismatches(rows):
    """Return a sorted list of distinct (sap_vendor_name, procurement_vendor_name) pairs whose
    normalised names differ."""
    pairs = set()
    for r in rows:
        sap = (r.get("sap_vendor_name") or "").strip()
        proc = (r.get("procurement_vendor_name") or "").strip()
        if sap and proc and normalise_name(sap) != normalise_name(proc):
            pairs.add((sap, proc))
    return sorted(pairs)


def photo_link_rate(rows):
    """Share of rows whose photo_file starts with the row's own wo_id (a correctly linked photo)."""
    if not rows:
        return 0.0
    linked = sum(
        1 for r in rows
        if (r.get("photo_file") or "").startswith(r.get("wo_id") or "__NONE__")
    )
    return linked / len(rows)


def report(rows):
    """Return a dict with keys: rows, missing_tag_rate, recoverable_tags (count),
    duplicate_vendor_names (count), name_mismatch_pairs (count), photo_link_rate."""
    return {
        "rows": len(rows),
        "missing_tag_rate": missing_tag_rate(rows),
        "recoverable_tags": len(recoverable_tags(rows)),
        "duplicate_vendor_names": len(duplicate_vendor_ids(rows)),
        "name_mismatch_pairs": len(name_mismatches(rows)),
        "photo_link_rate": photo_link_rate(rows),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(report(load_rows("data/data_quality_sample.csv")), indent=2))