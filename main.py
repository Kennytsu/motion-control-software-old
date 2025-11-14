"""
Complete Pick-and-Place Workflow
 
This script orchestrates the entire pick-and-place process:
1. Runs ComputerVision.py to detect components
2. Saves CV output to components.json under tray_data
3. Runs matching.py to match components with PCB data
4. Optionally runs the placement sequence
 
Usage:
    # Complete workflow with placement
    python main.py --run-placement --clear
   
    # Just CV + matching (no placement)
    python main.py --clear
   
    # Use existing CSV instead of running CV
    python main.py --rects-csv rectangles_info_mm.csv --run-placement
   
    # Custom CV output directory
    python main.py --cv-output-dir "C:\\path\\to\\cv\\output" --run-placement
"""
 
import argparse
import os
import subprocess
import sys
import csv
import json
from typing import List, Dict
import microcontroller
from matching import DataHandler
import socket
 
def find_printer_ip(printer_ip: str = None) -> str:
    """Find the printer IP address by trying common addresses."""
    if printer_ip:
        return printer_ip
   
    # Common printer IP addresses to try
    common_ips = [
        "10.157.29.232",   # Current IP
        "129.187.142.49",  # Original IP
        "129.187.142.25",  # Previous IP
        "192.168.1.100",   # Common local IP
        "192.168.0.100",   # Another common local IP
        "10.0.0.100",      # Another common local IP
    ]
   
    print("[SEARCH] Searching for printer...")
    for ip in common_ips:
        try:
            print(f"   Trying {ip}...")
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            result = sock.connect_ex((ip, 7125))
            sock.close()
            if result == 0:
                print(f"[OK] Found printer at {ip}")
                return ip
        except Exception:
            continue
   
    # If none found, return the original default
    print("[WARNING] Could not auto-detect printer IP, using default")
    return "10.157.29.232"
 
def run_computer_vision(cv_script: str, cv_output_dir: str = None) -> str:
    """Run ComputerVision.py and return the expected rectangles_info_mm.csv path."""
    print("[CV] Running ComputerVision.py...")
    try:
        result = subprocess.run([sys.executable, cv_script], check=True, capture_output=True, text=True)
        print("[OK] ComputerVision.py completed successfully")
        if result.stdout:
            print("CV Output:", result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] ComputerVision.py failed with return code {e.returncode}")
        print("\n=== STDOUT ===")
        if e.stdout:
            print(e.stdout)
        print("\n=== STDERR ===")
        if e.stderr:
            print(e.stderr)
        print("\n=== FULL ERROR INFO ===")
        print(f"Command: {e.cmd}")
        print(f"Return code: {e.returncode}")
        raise
   
    # Look for rectangles_info_mm.csv in the specified directory
    if cv_output_dir:
        csv_path = os.path.join(cv_output_dir, "rectangles_info_mm.csv")
    else:
        # Default path from ComputerVision.py (relative to script directory)
        script_dir = os.path.dirname(os.path.abspath(__file__))
        output_folder = os.path.join(script_dir, "sam_objects_similarity")
        csv_path = os.path.join(output_folder, "rectangles_info_mm.csv")
   
    if not os.path.exists(csv_path):
        # Try current directory as fallback
        fallback_path = "rectangles_info_mm.csv"
        if os.path.exists(fallback_path):
            print(f"[OK] Found CV output in current directory: {fallback_path}")
            return fallback_path
        else:
            raise FileNotFoundError(f"rectangles_info_mm.csv not found at {csv_path} or {fallback_path}. ComputerVision.py may have failed.")
   
    print(f"[OK] Found CV output: {csv_path}")
    return csv_path
 
 
def read_rectangles_info(csv_path: str) -> List[Dict[str, float]]:
    rows: List[Dict[str, float]] = []
    with open(csv_path, "r", newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for r in reader:
            rows.append({
                "idx": int(r["idx"]),
                "center_x_mm": float(r["center_x_mm"]),
                "center_y_mm": float(r["center_y_mm"]),
                "width_mm": float(r["width_mm"]),
                "height_mm": float(r["height_mm"]),
                "angle_deg": float(r["angle_deg"]),
            })
    return rows
 
 
def run_placement_sequence(components_json: str, printer_ip: str = None) -> None:
    """Run the placement sequence using the matched components."""
    print("[PLACEMENT] Starting placement sequence...")
   
    # Import here to avoid circular imports
    from microcontroller import KlipperAPI, SerialArduino
   
    # Find printer IP
    detected_ip = find_printer_ip(printer_ip)
    base_url = f"http://{detected_ip}:7125"
   
    # Default settings (can be overridden with environment variables)
    api_key = os.environ.get("MOONRAKER_API_KEY", None)
    serial_port = os.environ.get("PZ_SERIAL_PORT", "COM3")
    serial_connect = os.environ.get("PZ_SERIAL_CONNECT", "1") not in ("0", "false", "False")
   
    z_safe = float(os.environ.get("PZ_Z_SAFE", 55.0))
    z_pick = float(os.environ.get("PZ_Z_PICK", 42.0))
    feedrate_xy = float(os.environ.get("PZ_FXY", 3000.0))
    feedrate_z = float(os.environ.get("PZ_FZ", 1500.0))
    dwell_ms = int(os.environ.get("PZ_DWELL_MS", 200))
   
    print(f"Using settings:")
    print(f"- components.json: {components_json}")
    print(f"- base_url: {base_url}")
    print(f"- z_safe={z_safe}, z_pick={z_pick}, fxy={feedrate_xy}, fz={feedrate_z}")
    print(f"- dwell_ms={dwell_ms}")
    print(f"- serial_port={serial_port}, connect_serial={serial_connect}")
   
    # Load components.json
    with open(components_json, "r", encoding="utf-8") as f:
        data = json.load(f)
   
    # Create printer instance with serial support
    printer = KlipperAPI(
        base_url=base_url,
        api_key=api_key,
        serial_port=serial_port,
        connect_serial=serial_connect
    )
   
    # Load components.json into printer to access PCB_origin during placement
    try:
        printer.load_existing_json(components_json)
        print("[OK] Loaded PCB_origin from components.json")
    except Exception as e:
        print(f"[WARNING] Could not load PCB_origin from {components_json}: {e}")
   
    # Run placement
    try:
        printer.placement(
            json_data=data,
            z_safe=z_safe,
            z_pick=z_pick,
            feedrate_xy=feedrate_xy,
            feedrate_z=feedrate_z,
            dwell_ms=dwell_ms,
        )
        print("[OK] Placement sequence completed successfully!")
    except Exception as e:
        print(f"[ERROR] Placement sequence failed: {e}")
        raise
 
 
def main() -> None:
    parser = argparse.ArgumentParser(description="Complete pick-and-place workflow: CV → matching → placement")
    parser.add_argument("--cv-script", default="ComputerVision.py", help="Path to ComputerVision.py")
    parser.add_argument("--rects-csv", help="Optional: path to rectangles_info_mm.csv to skip running CV")
    parser.add_argument("--components-json", default="components.json")
    parser.add_argument("--pcb-csv", default="test1.csv", help="PCB CSV with placements")
    parser.add_argument("--pcb-csv-start-row", type=int, default=16)
    parser.add_argument("--pcb-csv-delim", default=";")
    parser.add_argument("--tray-origin-x", type=float, default=0.0)
    parser.add_argument("--tray-origin-y", type=float, default=0.0)
    parser.add_argument("--x-scale", type=float, default=1.0)
    parser.add_argument("--y-scale", type=float, default=1.0)
    parser.add_argument("--matching-mode", choices=["dimensions", "mpn"], default="dimensions")
    parser.add_argument("--dim-tolerance-percent", type=float, default=50.0)
    parser.add_argument("--dim-min-confidence", type=float, default=0.5)
    parser.add_argument("--run-placement", action="store_true", help="Run placement sequence after matching")
    parser.add_argument("--clear", action="store_true", help="Clear existing data before processing")
    parser.add_argument("--cv-output-dir", default=None, help="Directory where ComputerVision.py saves rectangles_info_mm.csv (defaults to script_dir/sam_objects_similarity)")
    parser.add_argument("--printer-ip", help="Printer IP address (e.g., 129.187.142.49). If not provided, will try common addresses.")
    args = parser.parse_args()
 
    print("[START] Starting complete pick-and-place workflow...")
   
    # Step 1: Run Computer Vision
    if args.rects_csv:
        print(f"[CSV] Using existing CSV: {args.rects_csv}")
        rects_csv = args.rects_csv
    else:
        rects_csv = run_computer_vision(args.cv_script, args.cv_output_dir)
 
    # Step 2: Prepare data handler
    handler = DataHandler()
    handler.load_existing_json(args.components_json)
    print(f"[JSON] Loaded existing JSON from: {os.path.abspath(args.components_json)}")
    print(f"   Initial PCB_data length: {len(handler.PCB_data)}")
    print(f"   Initial tray_data length: {len(handler.tray_data)}")
   
    # Clear data if requested
    if args.clear:
        print("[CLEAR] Clearing existing data...")
        handler.clear_data()
   
    # Step 3: Load PCB data from CSV
    print("[LOAD] Loading PCB data from CSV...")
    handler.load_csv(args.pcb_csv)
    print(f"   Loaded {len(handler.PCB_data)} PCB components")
   
    # Step 4: Import CV detections into tray_data
    print("[IMPORT] Importing CV detections into tray_data...")
    detections = read_rectangles_info(rects_csv)
    print(f"   Found {len(detections)} detections")
 
    for d in detections:
        # Calculate tray coordinates
        x_loc = args.tray_origin_x + args.x_scale * d["center_x_mm"]
        y_loc = args.tray_origin_y + args.y_scale * d["center_y_mm"]

        # Shorter side → width, longer → length
        width, length = sorted([d["width_mm"], d["height_mm"]])
        
        # Filter invalid detections
        max_dimension = max(width, length)
        min_dimension = min(width, length)
        aspect_ratio = max_dimension / min_dimension if min_dimension > 0 else 999
        area = width * length
        
        # Filter criteria: reject if too large, too thin, or too small
        if max_dimension > 50:  # Too large (likely PCB or large region)
            print(f"   SKIPPING CV-{d['idx']:.0f}: too large ({max_dimension:.2f}mm)")
            continue
        if aspect_ratio > 20:  # Too thin (likely detection artifact)
            print(f"   SKIPPING CV-{d['idx']:.0f}: aspect ratio too high ({aspect_ratio:.1f})")
            continue
        if area < 10:  # Too small (likely noise)
            print(f"   SKIPPING CV-{d['idx']:.0f}: too small ({area:.2f}mm²)")
            continue

        # Generate marking from idx
        marking = f"CV-{d['idx']:.0f}" if "idx" in d else "0"

        print(f"   Adding component {marking} at ({x_loc:.2f}, {y_loc:.2f}) size {width:.2f}x{length:.2f}")
       
        handler.add_component(
            z1=marking,
            z2="",
            z3="",
            x_location=x_loc,
            y_location=y_loc,
            pin_number=0,
            width=width,
            length=length
        )
 
    print(f"   Tray data length: {len(handler.tray_data)}")
 
    # Step 5: Run matching
    print("[MATCH] Running component matching...")
    print(f"   PCB components available: {len(handler.PCB_data)}")
    print(f"   Tray components detected: {len(handler.tray_data)}")
    print(f"   Using {args.dim_tolerance_percent}% tolerance")
   
    # Show some PCB component dimensions for debugging
    print("   Sample PCB component dimensions:")
    for i, comp in enumerate(handler.PCB_data[:3]):  # Show first 3
        for loc in comp.get("location", []):
            width = loc.get("Length", 0)
            length = loc.get("Width", 0)
            if width and length:
                print(f"     {comp.get('MPN', 'Unknown')}: {width}x{length} mm")
                break
   
    if args.matching_mode == "mpn":
        handler.match_MPN()
    else:
        handler.match_by_dimensions(
            tolerance_percent=args.dim_tolerance_percent,
            min_confidence=args.dim_min_confidence,
        )
 
    # Print matching summary
    handler.print_matching_summary()
 
    # Step 6: Save results
    print("[SAVE] Saving components.json...")
    handler.save_json(args.components_json)
    print("[OK] Matching completed and saved!")
 
    # Step 7: Run placement if requested
    if args.run_placement:
        print("\n" + "="*50)
        run_placement_sequence(args.components_json, args.printer_ip)
    else:
        print("\n[TIP] To run placement, use: python main.py --run-placement")
   
    print("\n[SUCCESS] Workflow completed!")
 
 
if __name__ == "__main__":
    main()