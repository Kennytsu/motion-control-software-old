import os
import sys
import csv
import argparse

# Ensure project root on sys.path
_here = os.path.dirname(__file__)
if _here not in sys.path:
    sys.path.insert(0, _here)

from matching import DataHandler


def _normalize_dims(width: float, length: float):
    a = float(width or 0)
    b = float(length or 0)
    return (min(a, b), max(a, b))


def _print_pcb_overview(handler: DataHandler):
    print("\n=== PCB OVERVIEW (from test1.csv) ===")
    total_locations = 0
    for pcb in handler.PCB_data:
        dims = pcb.get("dimensions", {})
        short, long = _normalize_dims(dims.get("width", 0), dims.get("length", 0))
        qty = int(pcb.get("quantity", 1))
        total_locations += qty
        print(f"- {pcb['MPN']}: qty={qty}, dims={short:.2f}x{long:.2f}")
    print(f"Total PCB locations: {total_locations}")


def _print_tray_overview(handler: DataHandler, title: str):
    print(f"\n=== {title} ===")
    for i, comp in enumerate(handler.tray_data, start=1):
        dims = comp.get("dimensions", {})
        short, long = _normalize_dims(dims.get("width", 0), dims.get("length", 0))
        x = comp["location"][0].get("x-location", 0)
        y = comp["location"][0].get("y-location", 0)
        mark = comp.get("markings", [{}])[0].get("m1", "")
        print(f"[{i:02d}] {mark or 'CV'} dims={short:.2f}x{long:.2f} at ({x:.1f},{y:.1f})")


def main():
    parser = argparse.ArgumentParser(description="Run CV → matching and print detailed diagnostics.")
    parser.add_argument("--cv-root", default=r"C:\\Users\\leonf\\OneDrive\\Documents\\SMDForge\\motion_control_software",
                        help="Root folder where ComputerVision.py writes outputs (sam_objects_similarity)")
    parser.add_argument("--tolerance", type=float, default=20.0, help="Dimension tolerance percent")
    parser.add_argument("--min-confidence", type=float, default=0.5, help="Minimum confidence for a match")
    parser.add_argument("--report-csv", default=None, help="Optional path to write a CSV match report")
    parser.add_argument("--swap-xy", action="store_true", default=True,
                        help="Swap X and Y from CV (handles camera flip). Use --no-swap-xy to disable.")
    parser.add_argument("--clear", action="store_true", help="Clear PCB_data and tray_data before loading fresh data")
    args = parser.parse_args()

    # Paths
    components_json = os.path.join(_here, "components.json")
    pcb_csv = os.path.join(_here, "test1.csv")

    # CV output directory used in ComputerVision.py
    rect_info_csv = os.path.join(args.cv_root, "sam_objects_similarity", "rectangles_info_mm.csv")

    if not os.path.exists(rect_info_csv):
        print(f"ComputerVision rectangles CSV not found: {rect_info_csv}")
        print("Run ComputerVision.py first, then retry.")
        sys.exit(1)

    handler = DataHandler()
    handler.load_existing_json(components_json)

    # Clear data if requested
    if args.clear:
        handler.clear_data()
        print("Cleared PCB_data and tray_data from components.json")

    # Load PCB CSV (PnP export)
    handler.load_csv(pcb_csv)
    _print_pcb_overview(handler)

    # Append detections from CV CSV into tray_data
    with open(rect_info_csv, "r", newline="", encoding="utf-8") as f_csv:
        reader = csv.DictReader(f_csv)
        count = 0
        for i, r in enumerate(reader, start=1):
            cx = float(r["center_x_mm"]) if r["center_x_mm"] else 0.0
            cy = float(r["center_y_mm"]) if r["center_y_mm"] else 0.0

            # Apply camera flip mapping if requested: real (x,y) = (y_mm, x_mm)
            if args.swap_xy:
                cx, cy = cy, cx
            w = float(r["width_mm"]) if r["width_mm"] else 0.0
            h = float(r["height_mm"]) if r["height_mm"] else 0.0

            handler.add_component(
                z1=f"CV-{i}",
                x_location=cx,
                y_location=cy,
                width=w,
                length=h,
            )
            count += 1

    print(f"Loaded {count} detections from ComputerVision output.")
    _print_tray_overview(handler, "TRAY DETECTIONS (pre-match)")

    # Perform matching
    matches = handler.match_by_dimensions(tolerance_percent=args.tolerance, min_confidence=args.min_confidence)
    print(f"\nTotal matches found: {matches}")
    handler.print_matching_summary()

    # Compact per-tray result table
    print("\n=== PER-TRAY RESULTS ===")
    headers = ["idx", "marking", "dims", "matched", "to", "conf"]
    print("\t".join(headers))
    for i, comp in enumerate(handler.tray_data, start=1):
        dims = comp.get("dimensions", {})
        s, l = _normalize_dims(dims.get("width", 0), dims.get("length", 0))
        loc = comp["location"][0]
        matched = bool(loc.get("matched", False))
        mi = loc.get("match_info", {})
        to_mpn = mi.get("matched_to", "-")
        conf = f"{mi.get('confidence', 0):.3f}" if matched else "-"
        marking = comp.get("markings", [{}])[0].get("m1", "") or "CV"
        print("\t".join([
            f"{i}", marking, f"{s:.2f}x{l:.2f}", "yes" if matched else "no", to_mpn, conf
        ]))

    # Matched count per MPN
    print("\n=== MATCH COUNT PER MPN ===")
    from collections import defaultdict
    mpn_to_counts = defaultdict(lambda: {"qty": 0, "matched": 0})
    for pcb in handler.PCB_data:
        qty = int(pcb.get("quantity", 1))
        matched_count = sum(1 for loc in pcb.get("location", []) if loc.get("matched_x-location", 0) != 0)
        mpn_to_counts[pcb["MPN"]]["qty"] += qty
        mpn_to_counts[pcb["MPN"]]["matched"] += matched_count
    for mpn, d in mpn_to_counts.items():
        print(f"- {mpn}: matched {d['matched']} / {d['qty']}")

    # Optional CSV report
    if args.report_csv:
        try:
            with open(args.report_csv, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["idx", "marking", "x", "y", "short", "long", "matched", "matched_to", "confidence"]) 
                for i, comp in enumerate(handler.tray_data, start=1):
                    dims = comp.get("dimensions", {})
                    s, l = _normalize_dims(dims.get("width", 0), dims.get("length", 0))
                    loc = comp["location"][0]
                    mi = loc.get("match_info", {})
                    w.writerow([
                        i,
                        comp.get("markings", [{}])[0].get("m1", "") or "CV",
                        loc.get("x-location", 0),
                        loc.get("y-location", 0),
                        f"{s:.3f}", f"{l:.3f}",
                        int(bool(loc.get("matched", False))),
                        mi.get("matched_to", ""),
                        f"{mi.get('confidence', 0):.6f}" if mi else "",
                    ])
            print(f"Report written to {args.report_csv}")
        except Exception as e:
            print(f"Failed to write report CSV: {e}")

    # Persist results back to components.json
    handler.save_json(components_json)
    print(f"Saved updated PCB_data/tray_data to {components_json}")


if __name__ == "__main__":
    main()
