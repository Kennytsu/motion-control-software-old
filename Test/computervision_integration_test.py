import os
import sys
import pytest

# Ensure project root on sys.path
_tests_dir = os.path.dirname(__file__)
_project_root = os.path.dirname(_tests_dir)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)

from matching import DataHandler


def _csv_path() -> str:
    return os.path.join(_project_root, "test1.csv")


@pytest.fixture()
def handler_with_pcb():
    handler = DataHandler()
    handler.load_csv(_csv_path())
    return handler


def test_computervision_like_detections_dimension_matching(handler_with_pcb: DataHandler):
    handler = handler_with_pcb

    # Simulate three detections that should match U1 (5x2), R1/R2/R3 (80x50), and C1-C5 (40x30)
    detections_mm = [
        {"width_mm": 5.0, "height_mm": 2.0, "center_x_mm": 10.0, "center_y_mm": 20.0},   # U1
        {"width_mm": 80.0, "height_mm": 50.0, "center_x_mm": 30.0, "center_y_mm": 40.0}, # R*
        {"width_mm": 40.0, "height_mm": 30.0, "center_x_mm": 50.0, "center_y_mm": 60.0}, # C*
    ]

    for idx, d in enumerate(detections_mm, start=1):
        handler.add_component(
            z1=f"CV-{idx}",
            x_location=d["center_x_mm"],
            y_location=d["center_y_mm"],
            width=d["width_mm"],
            length=d["height_mm"],
        )

    matches = handler.match_by_dimensions(tolerance_percent=10.0, min_confidence=0.6)

    assert matches >= 3, "Expected at least the three simulated detections to match by dimensions"

    for i in range(3):
        assert handler.tray_data[i]["location"][0]["matched"] is True
        info = handler.tray_data[i]["location"][0].get("match_info", {})
        assert info.get("method") == "dimensions_only"
        assert info.get("confidence", 0) >= 0.6


def test_roundtrip_from_test1_csv_dimensions(handler_with_pcb: DataHandler):
    handler = handler_with_pcb

    # Build tray components from PCB dimensions (simulate CV getting the same set, possibly swapped)
    # Also alternate swapped orientation to ensure normalization works
    idx = 1
    for pcb in handler.PCB_data:
        dims = pcb["dimensions"]
        w = float(dims.get("width", 0) or 0)
        l = float(dims.get("length", 0) or 0)
        if w == 0 or l == 0:
            continue
        qty = int(pcb.get("quantity", 1))
        for q in range(qty):
            if (idx % 2) == 0:
                tw, tl = l, w  # swapped
            else:
                tw, tl = w, l  # original
            # Use dummy positions; only dimensions matter for match_by_dimensions
            handler.add_component(z1=f"RT-{idx}", x_location=idx * 10.0, y_location=idx * 5.0, width=tw, length=tl)
            idx += 1

    matches = handler.match_by_dimensions(tolerance_percent=25.0, min_confidence=0.5)

    # Expect at least as many matches as tray entries since all tray dims mirror PCB
    assert matches == len(handler.tray_data)

    # Verify all tray entries got matched
    assert all(c["location"][0].get("matched", False) for c in handler.tray_data)
