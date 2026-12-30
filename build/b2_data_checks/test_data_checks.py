import os, sys
sys.path.insert(0, os.path.dirname(__file__))
import data_checks as dc

def row(wo, tag="", vid="V1", sap="Najm Steel Trading", proc="Najm Steel Trading", note="", photo=""):
    return {"wo_id": wo, "site": "S01", "equipment_tag": tag, "vendor_id": vid, "sap_vendor_name": sap,
            "procurement_vendor_name": proc, "notes_text": note, "photo_file": photo}

ROWS = [
    row("WO1", tag="P-1204A", photo="WO1_1.jpg"),
    row("WO2", note="Replace seal on pump C-3301, vibration high", photo="IMG_4411.jpg"),
    row("WO3", note="استبدال الختم للمعدة V-4410B بسبب الاهتزاز"),
    row("WO4", note="Valve V-220 isolated"),                      # V-220 is not a tag (3 digits)
    row("WO5", tag="M-2001", vid="V2", proc="NAJM STEEL TRADING CO."),
]

def test_missing_rate():
    assert dc.missing_tag_rate(ROWS) == 0.6

def test_tag_from_note():
    assert dc.tag_from_note("Replace seal on pump C-3301, vibration high") == "C-3301"
    assert dc.tag_from_note("استبدال الختم للمعدة V-4410B بسبب") == "V-4410B"
    assert dc.tag_from_note("Valve V-220 isolated") is None
    assert dc.tag_from_note("") is None

def test_recoverable_only_when_tag_missing():
    assert dc.recoverable_tags(ROWS) == [("WO2", "C-3301"), ("WO3", "V-4410B")]

def test_duplicate_vendor_ids():
    assert dc.duplicate_vendor_ids(ROWS) == {"Najm Steel Trading": {"V1", "V2"}}

def test_normalise_name():
    assert dc.normalise_name("AL FARIS TRADING CO.") == "alfaristrading"
    assert dc.normalise_name("Al Faris Trading Company LLC") == "alfaristrading"
    assert dc.normalise_name("AlFarisTrading Est.") == "alfaristrading"

def test_name_mismatches_ignore_format_only_differences():
    rows = ROWS + [row("WO6", sap="Najm Steel Trading", proc="Nejm Steel Trading")]
    assert dc.name_mismatches(rows) == [("Najm Steel Trading", "Nejm Steel Trading")]

def test_photo_link_rate():
    assert dc.photo_link_rate(ROWS) == 0.2

def test_report_on_real_file():
    path = os.path.join(os.path.dirname(__file__), "..", "..", "data", "data_quality_sample.csv")
    r = dc.report(dc.load_rows(path))
    assert r["rows"] == 300
    assert set(r) == {"rows", "missing_tag_rate", "recoverable_tags", "duplicate_vendor_names", "name_mismatch_pairs", "photo_link_rate"}
    assert 0 < r["missing_tag_rate"] < 1
