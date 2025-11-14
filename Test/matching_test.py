import os
import sys
import pytest

# Ensure project root is on sys.path so `matching.py` can be imported
_tests_dir = os.path.dirname(__file__)
_project_root = os.path.dirname(_tests_dir)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from matching import DataHandler


def _csv_path() -> str:
    # Resolve project root from this test file's directory
    tests_dir = os.path.dirname(__file__)
    project_root = os.path.dirname(tests_dir)
    return os.path.join(project_root, "test1.csv")


@pytest.fixture()
def handler_with_pcb():
    handler = DataHandler()
    handler.load_csv(_csv_path())
    return handler


def test_match_by_dimensions_basic(handler_with_pcb: DataHandler):
    handler = handler_with_pcb

    # Add tray components (5 matchable + 5 unmatchable as defined in matching.py)
    handler.add_test_tray_components()

    # Run dimension-only matching with forgiving settings (exact matches should score 1.0)
    matches = handler.match_by_dimensions(tolerance_percent=10.0, min_confidence=0.5)

    assert matches == 5, "Expected 5 tray components to match by dimensions"

    # First 5 were designed to match, last 5 to not match
    for idx, comp in enumerate(handler.tray_data):
        is_matched = comp["location"][0].get("matched", False)
        if idx < 5:
            assert is_matched, f"Tray component {idx+1} should be matched"
            info = comp["location"][0].get("match_info", {})
            assert info.get("method") == "dimensions_only"
            assert 0.5 <= info.get("confidence", 0) <= 1.0
        else:
            assert not is_matched, f"Tray component {idx+1} should NOT be matched"


def test_match_mpn_exact_match_and_unmatched(handler_with_pcb: DataHandler):
    handler = handler_with_pcb

    # Add one tray comp with exact MPN of U1 and one with a bogus marking
    handler.add_component(z1="18012015411H", x_location=10, y_location=20, width=5, length=2)
    handler.add_component(z1="NOPE123", x_location=30, y_location=40, width=1, length=1)

    handler.match_MPN()

    # First should be matched, second should not
    assert handler.tray_data[0]["location"][0].get("matched", False) is True
    assert handler.tray_data[1]["location"][0].get("matched", False) is False

    # Verify the PCB entry for the matched MPN received coordinates
    pcb = next(p for p in handler.PCB_data if p["MPN"] == "18012015411H")
    assert any(
        loc.get("matched_x-location", 0) == 10 and loc.get("matched_y-location", 0) == 20
        for loc in pcb["location"]
    )
