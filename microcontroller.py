import serial
import time
import requests
import math
import time
import json
import os
 
class SerialArduino:
    def __init__(self, port: str = "COM3", baudrate: int = 9600, timeout: float = 1.0):
        """
        Initialisiert die serielle Verbindung zum Arduino.
       
        :param port: COM-Port (Standard = COM9)
        :param baudrate: Baudrate (Standard = 9600)
        :param timeout: Timeout für serielle Kommunikation
        """
        self.port = port
        self.baudrate = baudrate
        self.timeout = timeout
        self.ser = None
 
    def connect(self):
        """Öffnet die serielle Verbindung."""
        self.ser = serial.Serial(self.port, self.baudrate, timeout=self.timeout)
        time.sleep(2)  # kleine Pause, bis Arduino bereit ist
        print(f"🔗 Verbunden mit {self.port} @ {self.baudrate} Baud")
 
    def disconnect(self):
        """Schließt die serielle Verbindung."""
        if self.ser and self.ser.is_open:
            self.ser.close()
            print("🔌 Verbindung geschlossen")
 
    def send_command(self, command: str):
        """Sendet einen Befehl an den Arduino und gibt die Antwort zurück."""
        if not self.ser or not self.ser.is_open:
            raise RuntimeError("Serielle Verbindung nicht geöffnet. Bitte zuerst connect() aufrufen.")
        print(f"DEBUG: Sending to Arduino: '{command}'")
        self.ser.write((command + "\n").encode("utf-8"))
        time.sleep(0.1)
        response = self.read_response()
        print(f"DEBUG: Arduino response: '{response}'")
        return response
 
    def set_brightness_ring(self, value: int):
        """Setzt die Ring Helligkeit (0–100 %)."""
        value = max(0, min(100, value))
        return self.send_command(f"BRIGHTNESS_RING {value}")
 
    def set_brightness_ambient(self, value: int):
    #"""Setzt die Ambient Helligkeit (0–100 %)."""
        value = max(0, min(100, value))
        return self.send_command(f"BRIGHTNESS_AMBIET {value}")
 
    def read_response(self):
        """Liest die Antwort des Arduino (falls vorhanden)."""
        lines = []
        while self.ser.in_waiting:
            line = self.ser.readline().decode("utf-8").strip()
            if line:
                lines.append(line)
        return lines
 
 
'''
if __name__ == "__main__":
    arduino = None
    try:
        arduino = SerialArduino(port="COM3")
        arduino.connect()
       
        print(arduino.set_brightness_ring(100))
        time.sleep(2)
        print(arduino.set_brightness_ring(50))
        time.sleep(2)
        print(arduino.set_brightness_ring(0))
   
    finally:
        if arduino:
            arduino.disconnect()
'''
 
 
class KlipperAPI(SerialArduino):
    def __init__(
        self,
        base_url: str,
        api_key: str = None,
        serial_port: str = None,
        serial_baudrate: int = 9600,
        serial_timeout: float = 1.0,
        connect_serial: bool = False,
        **kwargs,
    ):
        """
        :param base_url: z.B. "http://192.168.1.100:7125"
        :param api_key: Optional, falls Moonraker API-Key benötigt
        :param serial_port: COM-Port for Arduino (e.g., "COM9"). If provided and connect_serial=True, connects automatically.
        :param serial_baudrate: Baudrate for Arduino
        :param serial_timeout: Serial timeout for Arduino
        :param connect_serial: Whether to auto-connect serial on init
        """
        # Initialize SerialArduino base if serial is desired
        if serial_port is not None:
            SerialArduino.__init__(self, port=serial_port, baudrate=serial_baudrate, timeout=serial_timeout)
            if connect_serial:
                try:
                    self.connect()
                except Exception as e:
                    print(f"Warnung: Konnte Arduino nicht verbinden ({e})")
        else:
            # Create dummy attributes expected by SerialArduino methods
            self.ser = None
            self.port = None
            self.baudrate = None
            self.timeout = None
        self.base_url = base_url.rstrip('/')
        self.api_key = api_key
        self.headers = {'Content-Type': 'application/json'}
        if self.api_key and self.api_key.lower() != "none":
            self.headers['X-Api-Key'] = self.api_key
 
        # Standard-Nullpunkt
        self.home_x = 0.0
        self.home_y = 0.0
        self.home_z = 0.0
 
        # Mechanische Limits des Adventurer 5M
        self.x_min = -110.0
        self.x_max = 110.0
        self.y_min = -110.0
        self.y_max = 110.0
        self.z_min = 0.0
        self.z_max = 250.0
 
        # Extruder-Rad-Durchmesser (für extrude_angle)
        self.extruder_gear_diameter = 7.0  # Beispielwert in mm
 
        #json datei zeugs
 
        self.PCB_data = []
        self.tray_data = []       # <-- hier hinzufügen
        self.existing_data = {}
   
    #-------------JSON stuff---------------------
 
    def load_existing_json(self, filepath):
        """Lädt die bestehende JSON-Datei, alle Keys bleiben erhalten."""
        if os.path.exists(filepath):
            with open(filepath, "r", encoding="utf-8") as f:
                self.existing_data = json.load(f)
        else:
            self.existing_data = {}
 
        # PCB_data aus der existierenden Datei übernehmen, falls vorhanden
        self.PCB_data = self.existing_data.get("PCB_data", [])
 
 
 
    #---------------G Code to printer--------------------
 
    def send_gcode(self, gcode: str):
        """Sendet einen G-Code-Befehl über Moonraker API."""
        url = f"{self.base_url}/api/printer/command"  # <- /api/ hinzugefügt
        payload = {"commands": [gcode]}
        try:
            response = requests.post(url, headers=self.headers, json=payload, timeout=5)
            if response.ok:
                print(f"G-Code gesendet: {gcode}")
            else:
                print(f"Fehler beim Senden: {response.status_code} - {response.text}")
        except requests.RequestException as e:
            print(f"Fehler bei API-Verbindung: {e}")
 
    def move_xyz(self, x: float = None, y: float = None, z: float = None, feedrate: float = 3000):
        """Send raw absolute G1 moves with exactly the provided coordinates (no clamping, no home offsets)."""
        parts = []
        if x is not None:
            parts.append(f"X{float(x):.3f}")
        if y is not None:
            parts.append(f"Y{float(y):.3f}")
        if z is not None:
            parts.append(f"Z{float(z):.3f}")
        if not parts:
            print("Keine Achse angegeben.")
            return
        gcode = f"G1 {' '.join(parts)} F{feedrate}"
        self.send_gcode(gcode)
 
       
    def extrude_angle(self, angle_deg: float, feedrate: float = 300):
        """Extrudiert eine bestimmte Menge Filament basierend auf Winkel."""
        angle_deg = ((angle_deg + 180) % 360) - 180
        circumference = math.pi * self.extruder_gear_diameter
        mm = (angle_deg / 360.0) * circumference
        gcode = f"G1 E{mm:.3f} F{feedrate}"
        self.send_gcode(gcode)
 
    def home_all(self):
        """Homing: zuerst Y, dann X (optional auch Z)."""
        # Absolutpositionierung sicherstellen
        self.send_gcode("G90")
       
        # Erst Y
        self.send_gcode("G28 Y")
        print("Y-Achse gehomed.")
 
        # Dann X
        self.send_gcode("G28 X")
        print("X-Achse gehomed.")
 
        # Falls gewünscht, auch Z
       
        self.send_gcode("G28 Z")
        print("Z-Achse gehomed.")
 
        print("Homing abgeschlossen.")
 
    def set_home(self, x: float = 0, y: float = 0, z: float = 0):
        """Setzt den virtuellen Home-Punkt."""
        self.home_x = x
        self.home_y = y
        self.home_z = z
        print(f"Home-Punkt gesetzt auf X:{x}, Y:{y}, Z:{z}")
 
    def test(self, fan_speed: int = 255, fan_id: int = 0):
        """Testfunktion: Schaltet den Lüfter ein."""
        gcode = f"M106 P{fan_id} S{fan_speed}"
        self.send_gcode(gcode)
        print(f"Lüfter P{fan_id} auf {fan_speed} eingeschaltet.")
 
    # ---------------- Vacuum control (use fan output) -----------------
    def vacuum_on(self):
        """Turn ON vacuum pump via Arduino custom command."""
        try:
            print("DEBUG: Attempting to turn vacuum ON")
            self.send_command("VACUUM ON")
            print("DEBUG: Vacuum ON command sent successfully")
        except Exception as e:
            print(f"VACUUM ON failed: {e}")
 
    def vacuum_off(self):
        """Turn OFF vacuum pump via Arduino custom command."""
        try:
            # NOTE: Follows user's provided command spelling
            print("DEBUG: Attempting to turn vacuum OFF")
            self.send_command("VACUUM OFF")
            print("DEBUG: Vacuum OFF command sent successfully")
        except Exception as e:
            print(f"VACUUM OFF failed: {e}")
 
    def placement(
        self,
        json_data: dict,
        z_safe: float = 50.0,
        z_pick: float = 43.0,
        feedrate_xy: float = 3000,
        feedrate_z: float = 1500,
        dwell_ms: int = 200,
    ):
        """Pick-and-place using matching results in components.json.
 
        Sequence per matched location:
        - Safe Z, vacuum ON
        - Move to matched_x/y (tray), Z down to pick, Z up
        - Move to PCB x/y (board), Z down to place, vacuum OFF, Z up
        """
        print("[PLACEMENT] PLACEMENT FUNCTION CALLED - NEW VERSION!")
        pcb_data = json_data.get("PCB_data", [])
 
        # Ensure absolute positioning and safe height, then vacuum ON before starting
        self.send_gcode("G90")
        self.move_xyz(z=z_safe, feedrate=feedrate_z)
        self.vacuum_on()
 
        for comp in pcb_data:
            # Only process components marked as matched
            if not comp.get("matched", False):
                continue
 
            for loc in comp.get("location", []):
                # Normalize to float in case JSON contains strings
                def _to_float(v, default=0.0):
                    try:
                        return float(v)
                    except Exception:
                        return default
 
                pick_x = _to_float(loc.get("matched_x-location", 0.0))
                pick_y = _to_float(loc.get("matched_y-location", 0.0))
                place_x = _to_float(loc.get("x-location", 0.0))
                place_y = _to_float(loc.get("y-location", 0.0))
 
                # Apply PCB origin offset to placement target if present
                origin = self.existing_data.get("PCB_origin", {}) if hasattr(self, "existing_data") else {}
                origin_x = _to_float(origin.get("x", 0.0))
                origin_y = _to_float(origin.get("y", 0.0))
                place_x_with_origin = place_x + origin_x
                place_y_with_origin = place_y + origin_y
 
                # Skip if no matched pickup coordinates
                if (abs(pick_x) < 1e-6 and abs(pick_y) < 1e-6):
                    print(f"Skip {comp.get('MPN','?')} ({loc.get('designator','?')}): no matched pickup coords")
                    continue
 
                # Skip if PCB target location is zero (not yet defined in CSV)
                if (abs(place_x) < 1e-6 and abs(place_y) < 1e-6):
                    print(f"Skip {comp.get('MPN','?')} ({loc.get('designator','?')}): PCB target is (0,0)")
                    continue
 
                designator = loc.get("designator", "?")
                mpn = comp.get("MPN", "?")
                print(f"Pick {mpn} ({designator}) from ({pick_x:.3f},{pick_y:.3f}) -> place at ({place_x_with_origin:.3f},{place_y_with_origin:.3f}) [origin ({origin_x:.3f},{origin_y:.3f})]")
 
                # Safe Z
                self.move_xyz(z=z_safe, feedrate=feedrate_z)
 
                # Move to pickup XY (tray) - direct G1 to ensure exact coordinates
                pickup_gcode = f"G1 X{pick_x:.3f} Y{pick_y:.3f} F{feedrate_xy}"
                print(f"DEBUG: Sending pickup G1: {pickup_gcode}")
                self.send_gcode(pickup_gcode)
 
                # Pick: go down and up
                self.move_xyz(z=z_pick, feedrate=feedrate_z)
                # No wait - go directly up
                self.move_xyz(z=z_safe, feedrate=feedrate_z)
                # No wait - go directly to placement
 
                # Move to place XY (PCB) - direct G1 to ensure exact coordinates
                place_gcode = f"G1 X{place_x_with_origin:.3f} Y{place_y_with_origin:.3f} F{feedrate_xy}"
                print(f"DEBUG: Sending placement G1: {place_gcode}")
                self.send_gcode(place_gcode)
               
                # Wait for XY movement to complete before going down
                print(f"DEBUG: Waiting for XY movement to complete...")
                self.send_gcode("M400")  # Wait for XY movement to complete
 
                # Place: go down, vacuum OFF, dwell, go up
                print(f"DEBUG: Going down to Z={z_pick} for placement")
                self.move_xyz(z=z_pick, feedrate=feedrate_z)
               
                # Wait for Z movement to complete before turning vacuum OFF
                print(f"DEBUG: Waiting for Z movement to complete...")
                self.send_gcode("M400")  # Wait for Z movement to complete
               
                print(f"DEBUG: At placement height Z={z_pick}, turning vacuum OFF")
                self.vacuum_off()
                print(f"DEBUG: Dwell {dwell_ms}ms for component to settle")
                self.send_gcode(f"G4 P{max(0, int(dwell_ms))}")
                print(f"DEBUG: Going up to safe height Z={z_safe}")
                self.move_xyz(z=z_safe, feedrate=feedrate_z)
               
                # Wait for Z up movement to complete before turning vacuum ON
                self.send_gcode("M400")  # Wait for Z up movement to complete
                print(f"DEBUG: Z up movement complete, turning vacuum ON for next component")
                self.vacuum_on()
 
        # Turn vacuum OFF at the very end
        self.vacuum_off()
        print("Placement sequence completed - vacuum OFF")
        self.home_all()
 
    def test_move(self, x: float, y: float, z_safe: float = 50.0, z_lift: float = 44.0, feedrate_xy: float = 3000, feedrate_z: float = 600):
       
            # Absolutpositionierung sicherstellen
            self.send_gcode("G90")
 
            # 1️⃣ Z auf Sicherheitsposition bringen
            self.move_xyz(z=z_safe, feedrate=feedrate_z)
 
            # 2️⃣ Zu X/Y Koordinaten fahren
            self.move_xyz(x=x, y=y, feedrate=feedrate_xy)
 
            # 3️⃣ Auf Z-Lift hoch
            self.move_xyz(z=z_lift, feedrate=feedrate_z)
 
            # 4️⃣ 3 Sekunden warten
            import time
            time.sleep(3)
 
            # 5️⃣ Zurück auf Sicherheits-Z
            self.move_xyz(z=z_safe, feedrate=feedrate_z)
 
            print(f"Testbewegung abgeschlossen: X={x}, Y={y}, Z zurück auf {z_safe}")
 
 
   
# Beispiel: Nutzung der Klasse
if __name__ == "__main__":
    printer = KlipperAPI(base_url="http://10.157.29.232:7125", api_key=None)
    printer.extrude_angle(30,300)
    # Lüfter-Test
    #printer.test(fan_speed=0, fan_id=0)
   
    # Homing aller Achsen
    #printer.home_all()
   
    # Beispiel: Düse bewegen
    #printer.move_xyz(x=10, y=10, z=5)
    #printer.move_xyz(x=10, feedrate=600)
 
    # Beispiel: Extruder bewegen
    #printer.extrude_angle(90)