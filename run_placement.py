import os
import sys
import json
 
# Ensure project root on sys.path
_here = os.path.dirname(__file__)
if _here not in sys.path:
    sys.path.insert(0, _here)
 
from microcontroller import KlipperAPI, SerialArduino
 
 
def main():
    # Defaults (override with environment variables if desired)
    components_path = os.environ.get("COMPONENTS_JSON", os.path.join(_here, "components.json"))
    base_url = os.environ.get("MOONRAKER_URL", "http://10.157.29.232:7125")
    api_key = os.environ.get("MOONRAKER_API_KEY", None)
 
    z_safe = float(os.environ.get("PZ_Z_SAFE", 50.0))
    z_pick = float(os.environ.get("PZ_Z_PICK", 43.0))
    feedrate_xy = float(os.environ.get("PZ_FXY", 3000.0))
    feedrate_z = float(os.environ.get("PZ_FZ", 1500.0))
    dwell_ms = int(os.environ.get("PZ_DWELL_MS", 200))
 
    # Optional serial port for Arduino vacuum control
    serial_port = os.environ.get("PZ_SERIAL_PORT", "COM3")
    serial_connect = os.environ.get("PZ_SERIAL_CONNECT", "1") not in ("0", "false", "False")
 
    if not os.path.exists(components_path):
        print(f"components.json not found: {components_path}")
        sys.exit(1)
 
    with open(components_path, "r", encoding="utf-8") as f:
        data = json.load(f)
 
    print("Using settings:")
    print(f"- components.json: {components_path}")
    print(f"- base_url: {base_url}")
    print(f"- z_safe={z_safe}, z_pick={z_pick}, fxy={feedrate_xy}, fz={feedrate_z}")
    print(f"- dwell_ms={dwell_ms}")
    print(f"- serial_port={serial_port}, connect_serial={serial_connect}")
 
    printer = KlipperAPI(base_url=base_url, api_key=api_key)
 
    # Load components.json into printer to access PCB_origin during placement
    try:
        printer.load_existing_json(components_path)
    except Exception as e:
        print(f"Warning: could not load PCB_origin from {components_path}: {e}")
 
    # Best-effort serial connect for vacuum control without extra args
    if serial_connect:
        try:
            arduino = SerialArduino(port=serial_port)
            arduino.connect()
            printer.ser = arduino.ser
            printer.port = arduino.port
            printer.baudrate = arduino.baudrate
            printer.timeout = arduino.timeout
            print(f"Arduino serial attached on {serial_port}")
        except Exception as e:
            print(f"Warning: could not attach Arduino on {serial_port}: {e}")
 
    printer.placement(
        json_data=data,
        z_safe=z_safe,
        z_pick=z_pick,
        feedrate_xy=feedrate_xy,
        feedrate_z=feedrate_z,
        dwell_ms=dwell_ms,
    )
 
 
if __name__ == "__main__":
    main()
 