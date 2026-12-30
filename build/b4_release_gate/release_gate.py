"""B4 - Release gate for a new model/prompt version (standard library only).

Eval rows (data/eval_v1_3.csv, eval_v1_4.csv): case_id, category, language, expected, predicted.
Must-pass rows (data/must_pass_cases.csv): case_id, source_note, expected, v1_3_output, v1_4_output.
Run the tests:  pytest build/b4_release_gate -q
"""
import csv
from collections import defaultdict

CRITICAL = ("Gas release", "Injury", "Fire")


def load_rows(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def accuracy(rows):
    """Share of rows where predicted == expected (0 to 1)."""
    if not rows:
        return 0.0
    return sum(1 for r in rows if r["predicted"] == r["expected"]) / len(rows)


def by_language(rows):
    """Return {language: accuracy}."""
    buckets = defaultdict(list)
    for r in rows:
        buckets[r["language"]].append(r)
    return {lang: accuracy(rs) for lang, rs in buckets.items()}


def critical_errors(rows, critical=CRITICAL):
    """Return the sorted case_ids that are wrong AND whose category is in `critical`."""
    crit = set(critical)
    return sorted({
        r["case_id"]
        for r in rows
        if r.get("category") in crit and r["predicted"] != r["expected"]
    })


def must_pass_failures(cases, version_col):
    """Return the case_ids where cases[version_col] != expected (exact text match)."""
    return [c["case_id"] for c in cases if c.get(version_col) != c.get("expected")]


def gate(old_rows, new_rows, must_pass, version_col, max_overall_drop=0.01, max_slice_drop=0.03):
    """Decide whether the NEW version may be released. Return {"passed": bool, "reasons": [str, ...]}.

    Block (add a reason) when:
      - overall accuracy drops by MORE than max_overall_drop      -> reason starts with "overall"
      - any language slice drops by MORE than max_slice_drop      -> reason starts with "slice:<language>"
      - any critical-category error exists in the new version     -> reason starts with "critical"
      - any must-pass case fails in the new version               -> reason starts with "must_pass"
    An improvement in overall accuracy never cancels a blocking reason. passed = no reasons.
    """
    reasons = []

    old_acc = accuracy(old_rows)
    new_acc = accuracy(new_rows)
    if (old_acc - new_acc) > max_overall_drop:
        reasons.append(f"overall accuracy dropped from {old_acc:.3f} to {new_acc:.3f}")

    old_slices = by_language(old_rows)
    new_slices = by_language(new_rows)
    for lang in sorted(set(old_slices) & set(new_slices)):
        if (old_slices[lang] - new_slices[lang]) > max_slice_drop:
            reasons.append(f"slice:{lang} dropped from {old_slices[lang]:.3f} to {new_slices[lang]:.3f}")

    crit_errs = critical_errors(new_rows)
    if crit_errs:
        reasons.append(f"critical errors in new version: {', '.join(crit_errs)}")

    mp_fails = must_pass_failures(must_pass, version_col)
    if mp_fails:
        reasons.append(f"must_pass failures: {', '.join(mp_fails)}")

    return {"passed": len(reasons) == 0, "reasons": reasons}