import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import release_gate as rg

def mk(n_ar_ok, n_ar_bad, n_en_ok, n_en_bad, cat="Near miss"):
    rows, i = [], 0
    for lang, ok, bad in (("Arabic", n_ar_ok, n_ar_bad), ("English", n_en_ok, n_en_bad)):
        for k in range(ok + bad):
            i += 1
            rows.append({"case_id": f"E{i}", "category": cat, "language": lang, "expected": "A",
                         "predicted": "A" if k < ok else "B"})
    return rows

MP_OK = [{"case_id": "MP1", "expected": "x", "v": "x"}]
MP_BAD = [{"case_id": "MP1", "expected": "x", "v": "y"}, {"case_id": "MP2", "expected": "x", "v": "x"}]

def test_accuracy_and_language():
    r = mk(9, 1, 18, 2)
    assert rg.accuracy(r) == 27 / 30
    assert rg.by_language(r) == {"Arabic": 0.9, "English": 0.9}

def test_critical_errors_only_counts_wrong_critical_rows():
    r = mk(1, 1, 0, 0, cat="Gas release") + mk(0, 0, 1, 1, cat="Near miss")
    r = [dict(x, case_id=f"Z{i}") for i, x in enumerate(r)]
    assert rg.critical_errors(r) == ["Z1"]

def test_must_pass_failures():
    assert rg.must_pass_failures(MP_BAD, "v") == ["MP1"]

def test_gate_passes_clean_improvement():
    old, new = mk(8, 2, 16, 4), mk(9, 1, 17, 3)
    assert rg.gate(old, new, MP_OK, "v") == {"passed": True, "reasons": []}

def test_small_drop_is_allowed():
    old, new = mk(90, 10, 90, 10), mk(89, 11, 90, 10)   # overall -0.5 pt, Arabic -1 pt
    assert rg.gate(old, new, MP_OK, "v")["passed"]

def test_overall_drop_blocks():
    old, new = mk(90, 10, 90, 10), mk(88, 12, 88, 12)
    res = rg.gate(old, new, MP_OK, "v")
    assert not res["passed"] and any(x.startswith("overall") for x in res["reasons"])

def test_slice_drop_blocks_even_when_overall_improves():
    old, new = mk(27, 3, 61, 9), mk(24, 6, 67, 3)
    res = rg.gate(old, new, MP_OK, "v")
    assert not res["passed"]
    assert any(x.startswith("slice:Arabic") for x in res["reasons"])
    assert not any(x.startswith("overall") for x in res["reasons"])

def test_critical_and_must_pass_block():
    old = mk(5, 0, 5, 0, cat="Gas release")
    new = mk(5, 0, 4, 1, cat="Gas release")
    res = rg.gate(old, new, MP_BAD, "v")
    assert any(x.startswith("critical") for x in res["reasons"])
    assert any(x.startswith("must_pass") for x in res["reasons"])

def test_real_files_load():
    d = os.path.join(os.path.dirname(__file__), "..", "..", "data")
    assert len(rg.load_rows(os.path.join(d, "eval_v1_3.csv"))) == 100
